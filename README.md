# APE 9: aplicación multicapa con Docker

**Resultado de aprendizaje R3** · Contenedores, persistencia y comparación con máquinas virtuales.

Este repositorio implementa una API Flask (capa de aplicación) conectada a PostgreSQL (capa de datos). Compose crea una red privada `backend`, espera a que PostgreSQL esté saludable y persiste los datos en el volumen `postgres_data`.

## Requisitos

- Docker Engine y el complemento Docker Compose (`docker compose`), o Podman con `podman-compose`.
- Git y curl.

## Ejecución reproducible

```bash
git clone <URL_DEL_REPOSITORIO>
cd "Práctica 10"
cp .env.example .env
# Cambia DB_PASSWORD antes de publicar el servicio fuera de un entorno local.
docker compose up --build -d
docker compose ps
curl http://localhost:18000/
curl http://localhost:18000/health
curl http://localhost:18000/visitas
```

La ruta `/visitas` crea un registro en PostgreSQL por cada llamada. PostgreSQL no publica su puerto en el host: la aplicación lo alcanza por el DNS interno `db:5432`. El host usa 18000 para evitar conflictos comunes; se cambia en `.env` con `APP_PORT`.

## Operación y diagnóstico

```bash
docker compose logs -f app db       # observar logs
docker compose exec app sh          # entrar al contenedor de aplicación
docker compose exec db psql -U laboratorio -d laboratorio
docker compose exec db psql -U laboratorio -d laboratorio -c 'SELECT * FROM visitas;'
docker compose port app 8000        # puerto publicado
docker compose down                 # detiene y elimina contenedores/red
docker compose down -v              # además borra el volumen (¡pierde datos!)
```

## Multi-stage, CMD y ENTRYPOINT

`Dockerfile` usa `builder` para crear wheels de dependencias y `runtime` para instalarlas sin herramientas de compilación ni caché. Solo se copian a runtime los artefactos necesarios. `ENTRYPOINT ["gunicorn"]` fija el ejecutable principal; `CMD [...]` aporta argumentos predeterminados y puede sustituirse al ejecutar el contenedor. Variables de configuración se inyectan desde Compose y `.env`; no se guardan secretos reales en Git.

`Dockerfile.baseline` es una referencia deliberadamente más pesada, de una etapa y basada en `python:3.12` completo. Para hacer una comparación local justa:

```bash
docker build -f Dockerfile.baseline -t laboratorio-multicapa:baseline .
docker build -f Dockerfile -t laboratorio-multicapa:multi .
docker image ls laboratorio-multicapa
docker image inspect laboratorio-multicapa:baseline --format '{{.Size}}'
docker image inspect laboratorio-multicapa:multi --format '{{.Size}}'
```

Anota tamaños en bytes y calcula: `reducción (%) = (tamaño_baseline - tamaño_multi) / tamaño_baseline * 100`. Las cifras dependen de arquitectura, caché, versiones y capas base; por honestidad no se inventan resultados. Registra las medidas que obtengas en `informe-laboratorio.md` y actualiza el PDF.

### Medición realizada en este entorno

| Imagen | Bytes | MiB |
|---|---:|---:|
| `laboratorio-multicapa:baseline` | 1.655.730.172 | 1.579,03 |
| `laboratorio-multicapa:multi` | 216.795.128 | 206,75 |

Reducción: **86,91 %** (1.438.935.044 bytes). La referencia usa `python:3.12` y el runtime optimizado `python:3.12-slim`, así que la diferencia refleja tanto la base más ligera como el multi-stage.

## Contenedores frente a máquinas virtuales

Los contenedores comparten el kernel del host, arrancan rápido, consumen menos recursos y permiten empaquetar/desplegar servicios con consistencia. Su aislamiento es menor que el de una VM y una vulnerabilidad del kernel puede afectar a varios contenedores; además hay que gestionar imágenes, secretos, redes y persistencia. Las VM virtualizan hardware y llevan un sistema operativo invitado: ofrecen mayor separación y permiten kernels distintos, a cambio de más RAM/CPU/almacenamiento y arranques más lentos. No son alternativas excluyentes: se ejecutan contenedores dentro de VM para añadir una capa de aislamiento.

## Principios R3

- **Solidaridad:** documentar pasos, errores y soluciones para que el equipo pueda reproducir la práctica; compartir un entorno común reduce barreras.
- **Transparencia:** explicar arquitectura, variables, límites y resultados reales de tamaño, sin ocultar diferencias ni inventar mediciones.
- **Responsabilidad:** proteger credenciales, limitar exposición de puertos, usar usuario no root en la aplicación y advertir que `down -v` elimina datos.
- **Honestidad:** distinguir el ejemplo educativo de un despliegue productivo; declarar límites de aislamiento, seguridad, disponibilidad y mediciones.

## Estructura

```text
app.py                    API y acceso a datos
Dockerfile                construcción multi-stage
Dockerfile.baseline       referencia de comparación
docker-compose.yml        servicios, red, volumen y healthcheck
requirements.txt          dependencias fijadas
.env.example              configuración de ejemplo sin secreto real
informe-laboratorio.md    memoria editable y registro de mediciones
informe-laboratorio.pdf   informe para entregar
```

## APE 10: despliegue en AWS

El workflow `.github/workflows/publish-image.yml` publica la imagen en GHCR al hacer push a `main`. En GitHub, habilita Actions y el permiso de escritura a Packages. En AWS crea la EC2 en la subred pública y RDS PostgreSQL en subred privada. Configura el SG de RDS para aceptar TCP/5432 **solo desde el SG de EC2**; no asignes acceso público a RDS. Limita SSH a tu IP.

En la EC2 instala Docker Compose y coloca `compose.prod.yml` (o clona el repo). Si el paquete GHCR es privado, inicia sesión en GHCR desde EC2 con un token de solo lectura de paquetes. Crea `.env.prod` a partir de `.env.prod.example`, reemplaza la imagen con `ghcr.io/usuario/repositorio:latest` y configura endpoint RDS, base, usuario y contraseña. No copies credenciales reales al repositorio.

```bash
docker compose --env-file .env.prod -f compose.prod.yml pull
docker compose --env-file .env.prod -f compose.prod.yml up -d
docker compose --env-file .env.prod -f compose.prod.yml ps
curl http://IP_O_DNS_PUBLICO/health
curl http://IP_O_DNS_PUBLICO/visitas
```

Configura el SG de EC2 para permitir el puerto publicado (80 por defecto; preferible HTTPS con un proxy/certificado si se expone públicamente). El puerto de RDS nunca debe abrirse a `0.0.0.0/0`.
