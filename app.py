import os
import time

import psycopg
from flask import Flask, jsonify

app = Flask(__name__)


def connect_with_retry():
    for attempt in range(30):
        try:
            return psycopg.connect(
                host=os.getenv("DB_HOST", "db"),
                port=os.getenv("DB_PORT", "5432"),
                dbname=os.getenv("DB_NAME", "laboratorio"),
                user=os.getenv("DB_USER", "laboratorio"),
                password=os.getenv("DB_PASSWORD", "cambiar-en-produccion"),
                connect_timeout=3,
            )
        except psycopg.OperationalError:
            if attempt == 29:
                raise
            time.sleep(2)


@app.get("/")
def index():
    return jsonify(
        servicio="api-laboratorio",
        estado="activo",
        mensaje="Aplicación multicapa Flask + PostgreSQL en contenedores",
        health="/health",
    )


@app.get("/health")
def health():
    with connect_with_retry() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT version()")
            version = cursor.fetchone()[0]
    return jsonify(estado="ok", base_de_datos="conectada", version=version)


@app.get("/visitas")
def visits():
    with connect_with_retry() as connection:
        with connection.cursor() as cursor:
            cursor.execute("CREATE TABLE IF NOT EXISTS visitas (id BIGSERIAL PRIMARY KEY, creada_en TIMESTAMPTZ NOT NULL DEFAULT NOW())")
            cursor.execute("INSERT INTO visitas DEFAULT VALUES RETURNING id, creada_en")
            visit_id, created_at = cursor.fetchone()
    return jsonify(id=visit_id, creada_en=created_at.isoformat())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("APP_PORT", "8000")))
