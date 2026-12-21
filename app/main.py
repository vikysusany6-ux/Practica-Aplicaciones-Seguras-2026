import hmac
import logging
import os
import sqlite3
from html import escape
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
log = logging.getLogger("seguridad")

# Sin /docs ni /redoc: en producción no se publica la documentación interna
app = FastAPI(title="Aplicaciones Seguras UTP", docs_url=None, redoc_url=None)
app.mount(
    "/static",
    StaticFiles(directory=Path(__file__).parent / "static"),
    name="static",
)


def registrar_evento(nombre, **datos):
    """Registra un evento de seguridad.

    Los valores van con !r: un salto de línea enviado por el usuario
    no puede falsificar líneas del registro (log injection).
    """
    detalle = " ".join(f"{clave}={valor!r}" for clave, valor in datos.items())
    log.warning("%s %s", nombre, detalle)


@app.middleware("http")
async def cabeceras_seguras(request: Request, call_next):
    respuesta = await call_next(request)
    respuesta.headers["Content-Security-Policy"] = "default-src 'self'"
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["X-Frame-Options"] = "DENY"
    respuesta.headers["Strict-Transport-Security"] = "max-age=31536000"
    return respuesta


def build_catalog():
    with sqlite3.connect(":memory:") as database:
        database.execute("CREATE TABLE modulos (id INTEGER PRIMARY KEY, nombre TEXT)")
        database.executemany(
            "INSERT INTO modulos VALUES (?, ?)",
            [(1, "Análisis estático"), (2, "Revisión de código")],
        )
        return database


def module_payload(row):
    return {"id": row[0], "nombre": row[1], "estado": "Disponible para consulta"}


@app.api_route("/", methods=["GET", "HEAD"], response_class=HTMLResponse)
def portada():
    filas = "".join(f"<li>{escape(modulo['nombre'])}</li>" for modulo in list_modules())
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Aplicaciones Seguras UTP</title>
  <link rel="stylesheet" href="/static/estilos.css">
</head>
<body>
  <main>
    <p>Universidad Tecnológica de Panamá</p>
    <h1>Aplicaciones Seguras</h1>
    <p>Versión 2: desplegada por el pipeline seguro.</p>
    <h2>Módulos</h2>
    <ul>{filas}</ul>
  </main>
</body>
</html>"""


@app.api_route("/health", methods=["GET", "HEAD"])
def health():
    return {"status": "ok"}  # sin versiones, rutas ni datos internos


@app.get("/modulos")
def list_modules():
    database = build_catalog()
    try:
        rows = database.execute("SELECT id, nombre FROM modulos ORDER BY id").fetchall()
        return [module_payload(row) for row in rows]
    finally:
        database.close()


@app.get("/modulos/{module_id}")
def get_module(module_id: int):
    database = build_catalog()
    try:
        row = database.execute(
            "SELECT id, nombre FROM modulos WHERE id = ?", (module_id,)
        ).fetchone()
    finally:
        database.close()
    if row is None:
        raise HTTPException(status_code=404, detail="Módulo inexistente")
    return module_payload(row)


class Credenciales(BaseModel):
    usuario: str = Field(min_length=1, max_length=50)
    contrasena: str = Field(min_length=1, max_length=128)


@app.post("/acceso")
def acceso(datos: Credenciales, request: Request):
    """Acceso de demostración. La clave sale de DEMO_PASSWORD; sin ella nadie entra."""
    clave = os.environ.get("DEMO_PASSWORD", "")
    usuario_ok = hmac.compare_digest(datos.usuario.encode(), b"demo")
    clave_ok = bool(clave) and hmac.compare_digest(
        datos.contrasena.encode(), clave.encode()
    )
    if not (usuario_ok and clave_ok):
        # Nunca se registra la contraseña
        registrar_evento("login_fallido", usuario=datos.usuario, ruta=request.url.path)
        raise HTTPException(status_code=401, detail="Usuario o contraseña incorrectos")
    return {"mensaje": "Acceso concedido (demostración)"}
