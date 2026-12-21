import logging
import secrets

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_portada_y_health():
    portada = client.get("/")
    assert portada.status_code == 200
    assert "Análisis estático" in portada.text
    assert client.head("/").status_code == 200
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/static/estilos.css").status_code == 200


def test_cabeceras_de_seguridad():
    # X-Frame-Options la vigila el workflow Monitoreo en producción (paso 8)
    cabeceras = client.get("/").headers
    assert cabeceras["content-security-policy"] == "default-src 'self'"
    assert cabeceras["x-content-type-options"] == "nosniff"
    assert "max-age" in cabeceras["strict-transport-security"]


def test_login_fallido_se_registra_sin_la_clave(caplog):
    clave = secrets.token_hex(8)
    with caplog.at_level(logging.WARNING, logger="seguridad"):
        respuesta = client.post(
            "/acceso", json={"usuario": "ana\nfalsa", "contrasena": clave}
        )
    assert respuesta.status_code == 401
    assert "login_fallido" in caplog.text
    assert "ana\\nfalsa" in caplog.text
    assert clave not in caplog.text


def test_login_correcto(monkeypatch):
    clave = secrets.token_hex(8)
    monkeypatch.setenv("DEMO_PASSWORD", clave)
    respuesta = client.post("/acceso", json={"usuario": "demo", "contrasena": clave})
    assert respuesta.status_code == 200
