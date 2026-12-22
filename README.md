# Práctica Aplicaciones Seguras 2026

Laboratorio UTP con FastAPI, SQLite en memoria y datos ficticios. Ejecuta la API solo en tu equipo.

Con Python 3.11 o posterior, instala las dependencias en un entorno virtual y ejecuta:

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Consulta la portada en `http://127.0.0.1:8000/` y la API en `http://127.0.0.1:8000/modulos`.

Escanea la carpeta `app` con la instancia de SonarQube del curso. Registra la regla, la ubicación y una corrección propuesta para cada hallazgo que revises.
