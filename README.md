# gcSantoto

gcSantoto es una plataforma web para apoyar el seguimiento de la gestion curricular, academica y documental de programas universitarios. El sistema centraliza el registro de evidencias, consultas por rol, consolidacion de informacion por modulo y generacion de reportes para facilitar procesos de acompanamiento, revision y toma de decisiones academicas.

## Objetivo del sistema

El objetivo principal es ofrecer una herramienta institucional para organizar informacion curricular que normalmente se encuentra distribuida en archivos, formularios y reportes manuales. La aplicacion permite consultar avances por modulo, registrar datos de seguimiento, revisar evidencias asociadas y descargar reportes desde una interfaz web con control de acceso.

## Funciones implementadas

- Autenticacion local con correo o documento y contrasena.
- Manejo de sesiones con tokens JWT y renovacion mediante refresh token.
- Cambio de contrasena desde el perfil del usuario autenticado.
- Seleccion de rol activo cuando el usuario tiene mas de un rol asignado.
- Navegacion adaptada al rol activo del usuario.
- Administracion basica de usuarios, roles, dependencias y estructura academica.
- Registro y consulta de seguimiento a Syllabus.
- Gestion de encuestas de Syllabus, preguntas, opciones y respuestas de estudiantes.
- Seguimiento semanal de actividades, cumplimiento y observaciones del Syllabus.
- Registro de analisis cualitativo por asignatura.
- Registro de evidencias asociadas a los modulos academicos.
- Pre revision de evidencias por lider curricular.
- Vista de entregas del docente para consultar estado de aprobacion o solicitud de cambios.
- Seguimiento de Dimension Ambiental con ODS, estrategias, resultados y evidencias.
- Seguimiento de Estrategias Pedagogicas y Didacticas.
- Registro de proyectos de aula vinculados al modulo pedagogico.
- Seguimiento de Internacionalizacion del Curriculo.
- Seguimiento de Pruebas Tipo Saber Pro por competencia.
- Seguimiento de Emprendimiento e Innovacion.
- Vista principal de avance con accesos a modulos, resumen del estado del sistema y descarga de PDF.
- Generacion de PDF de avance desde el backend.
- Carga inicial de datos de demostracion para probar el flujo completo.

## Modulos principales

### Autenticacion y perfil

El sistema permite iniciar sesion con correo o documento. Cada usuario tiene roles asignados dentro de una dependencia academica, y esos roles determinan que vistas y acciones puede utilizar. Desde el perfil se puede revisar informacion basica, cambiar la contrasena y alternar el rol activo cuando aplica.

### Administracion

El modulo de administracion permite gestionar usuarios y estructura institucional basica. Incluye resumen de catalogos, busqueda de usuarios, activacion o desactivacion, asignacion de roles y administracion de dependencias academicas.

### Syllabus

El modulo de Syllabus permite hacer seguimiento al cumplimiento de actividades academicas. Incluye encuestas, bancos de preguntas, respuestas de estudiantes, analisis de resultados, bitacora semanal, observaciones estructurales y generacion de informacion para reportes.

### Evidencias y pre revision

Los modulos academicos pueden asociar evidencias documentales. El flujo de pre revision permite que un lider curricular revise archivos, apruebe evidencias, solicite ajustes o registre observaciones antes de consolidar la informacion.

### Entregas docentes

La vista de entregas docentes permite que los profesores consulten los registros relacionados con sus grupos y el estado de revision de las evidencias presentadas.

### Dimension Ambiental

Permite registrar estrategias relacionadas con sostenibilidad, Objetivos de Desarrollo Sostenible, resultados obtenidos, recursos de apoyo, porcentajes de desempeno y evidencias.

### Estrategias Pedagogicas

Permite registrar estrategias didacticas aplicadas en el aula, poblacion impactada, resultados obtenidos, recursos utilizados, evidencias y proyectos de aula asociados.

### Internacionalizacion

Permite documentar acciones de internacionalizacion curricular como clases espejo, bibliografia internacional, actividades con enfoque global y resultados asociados.

### Saber Pro

Permite registrar estrategias orientadas al fortalecimiento de competencias genericas y especificas evaluadas en pruebas tipo Saber Pro.

### Innovacion y emprendimiento

Permite registrar iniciativas academicas relacionadas con emprendimiento, innovacion, ideacion, validacion temprana y resultados alcanzados.

### Ruta SEA

La interfaz incluye una vista de Ruta SEA orientada a presentar el alcance del modulo: momentos de ingreso, permanencia y egreso, banco de preguntas, evidencias y reportes institucionales.

## Roles de usuario

El sistema trabaja con roles academicos que restringen vistas y acciones:

- Admin
- Rector
- Vicerrector Academico
- Director DEA
- Decano Division
- Decano Facultad
- Docente Curriculo
- Docente SEA
- Docente
- Estudiante

## Arquitectura

El proyecto esta organizado en dos aplicaciones principales:

- `backend/`: API construida con FastAPI, SQLAlchemy y PostgreSQL.
- `frontend/`: aplicacion web construida con React, TypeScript, Vite y Tailwind CSS.

La arquitectura del backend separa responsabilidades por capas:

- `domain`: entidades y modelos de dominio.
- `application`: casos de uso y puertos.
- `infrastructure`: persistencia, seguridad, almacenamiento y generacion de reportes.
- `interfaces`: rutas HTTP, dependencias y esquemas de API.

## Tecnologias principales

- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- Pydantic
- JWT
- React
- TypeScript
- Vite
- Tailwind CSS
- Lucide React
- Docker Compose

## Estructura del proyecto

```text
backend/
  app/
  database/
  templates/
frontend/
  public/
  src/
compose.yaml
README.md
```

## Requisitos

- Python 3.11+
- Node.js 20+
- Docker y Docker Compose
- PostgreSQL client tools, como `psql`

## Configuracion local

Crear los archivos de entorno:

```bash
cp .env.example .env
cp frontend/.env.example frontend/.env
```

Levantar PostgreSQL:

```bash
docker compose up -d
```

Cargar estructura y datos iniciales:

```bash
psql "$DATABASE_URL" -f backend/database/01_schema.sql
psql "$DATABASE_URL" -f backend/database/02_seed_data.sql
```

## Ejecutar backend

```bash
PYTHONPATH=backend python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

La API queda disponible en:

```text
http://127.0.0.1:8000/api/v1
```

## Ejecutar frontend

Instalar dependencias:

```bash
npm --prefix frontend install
```

Iniciar servidor de desarrollo:

```bash
npm --prefix frontend run dev
```

La aplicacion queda disponible normalmente en:

```text
http://127.0.0.1:5173
```

## Usuario demo

```text
Correo: admin.demo@example.edu
Contrasena: DemoPublic2026!
```

## Reporte PDF

Desde la vista principal se puede descargar un PDF de avance mediante el boton `Descargar avance PDF`. El archivo se genera desde el backend en el endpoint:

```text
GET /api/v1/reports/demo-pdf
```

## Repositorio

Codigo fuente disponible en:

```text
https://github.com/DIALVEBE/gcsantoto-public-mvp
```
