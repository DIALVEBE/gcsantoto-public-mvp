# gcSantoto Public MVP

Version publica y simplificada de gcSantoto, enfocada en mostrar avances reales de seguimiento curricular sin publicar informacion sensible.

## Alcance incluido

- Autenticacion local con roles academicos.
- Modulos curriculares principales: Syllabus, Dimension Ambiental, Estrategias Pedagogicas, Internacionalizacion, Saber Pro e Innovacion.
- Vista inicial simplificada para el MVP publico.
- Generacion de un PDF de avance desde el backend.
- Seed de demostracion con usuarios y datos ficticios.

## Fuera de alcance publico

- Dashboard institucional avanzado.
- Modulo de notificaciones.
- Operacion completa de Ruta SEA.
- Datos reales, historicos privados, credenciales, buzones SMTP o documentos internos.

## Requisitos

- Python 3.11+
- Node.js 20+
- Docker y Docker Compose

## Configuracion local

```bash
cp .env.example .env
cp frontend/.env.example frontend/.env
docker compose up -d
psql "$DATABASE_URL" -f backend/database/01_schema.sql
psql "$DATABASE_URL" -f backend/database/02_seed_data.sql
```

## Ejecutar

Backend:

```bash
PYTHONPATH=backend python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Frontend:

```bash
npm --prefix frontend install
npm --prefix frontend run dev
```

## Usuario demo

- Correo: `admin.demo@example.edu`
- Contrasena: `DemoPublic2026!`

La descarga PDF esta disponible desde el boton `Descargar avance PDF` en la vista inicial.
