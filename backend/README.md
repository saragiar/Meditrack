# MediTrack Backend API

## Requisitos previos

- Python 3.11 o superior
- PostgreSQL 17 con extensión PostGIS

## Instalación

1. Clonar el repositorio
2. Crear y activar entorno virtual
3. Instalar dependencias: `pip install -r requirements.txt`
4. Copiar `.env.example` a `.env` y configurar la base de datos
5. Crear la base de datos: `python crear_tablas.py`
6. Ejecutar el servidor: `uvicorn main:app --reload`