# MediTrack Backend API

Backend en FastAPI para busqueda de medicamentos, disponibilidad en droguerias, comparacion de precios, recomendaciones inteligentes, inventario administrativo y analitica basica.

## Stack

- FastAPI
- PostgreSQL + PostGIS
- JWT
- OpenStreetMap por defecto
- Google Maps/Places opcional
- pandas + scikit-learn para analitica

## Instalacion

1. Crear y activar entorno virtual.
2. Instalar dependencias:

```bash
pip install -r requirements.txt
```

3. Copiar variables de entorno:

```bash
copy .env.example .env
```

4. Configurar `DATABASE_URL`, `SECRET_KEY` y, si usaras Google, `GOOGLE_MAPS_API_KEY`.
5. Crear tablas y extension PostGIS:

```bash
python crear_tablas.py
```

6. Ejecutar API:

```bash
uvicorn main:app --reload
```

En modo final Swagger queda deshabilitado por defecto. Para desarrollo puedes activarlo cambiando:

```env
HABILITAR_DOCS=true
```

## Endpoints principales

- `GET /`: estado general de la API.
- `GET /health`: verificacion rapida de salud.
- `GET /api/v1/app/inicio`: configuracion inicial para el frontend, incluido el widget de ciudad.
- `POST /api/v1/auth/registro`: registro de usuario.
- `POST /api/v1/auth/login`: inicio de sesion y JWT.
- `POST /api/v1/busqueda/medicamentos`: busca medicamento, calcula distancia, disponibilidad, precio y puntaje.
- `POST /api/v1/recomendaciones/mejor-opcion?criterio=balanceado`: recomienda por `cercana`, `barata`, `disponibilidad` o `balanceado`.
- `GET /api/v1/droguerias/cercanas`: busca droguerias cercanas por OpenStreetMap o Google Places.
- `GET /api/v1/ubicaciones/configuracion-inicial`: datos para mostrar selector inicial de ciudad.
- `GET /api/v1/ubicaciones/ciudades`: ciudades disponibles para el widget inicial.
- `POST /api/v1/droguerias`: registra drogueria manualmente. Requiere admin.
- `POST /api/v1/medicamentos`: registra medicamento. Requiere admin.
- `PUT /api/v1/inventario/{inventario_id}`: actualiza stock/precio. Requiere admin o farmacia.
- `GET /api/v1/analitica/inventario`: resumen de inventario con pandas/scikit-learn. Requiere admin.

## Ejemplo de busqueda

```json
{
  "consulta": "acetaminofen 500 mg",
  "ciudad": "bogota",
  "latitud": 4.710989,
  "longitud": -74.072092,
  "distancia_maxima_km": 5,
  "ordenar_por": "balanceado"
}
```

Si el frontend ya tiene una ciudad seleccionada, puede enviar solo `ciudad` y omitir `latitud`/`longitud`:

```json
{
  "consulta": "acetaminofen 500 mg",
  "ciudad": "medellin",
  "distancia_maxima_km": 10,
  "ordenar_por": "balanceado"
}
```

## Mapas

Por defecto usa OpenStreetMap/Nominatim. Para Google Maps:

```env
PROVEEDOR_GEOCODIFICACION=google
GOOGLE_MAPS_API_KEY=tu_api_key
```

La API de Google debe tener habilitado Places API y Geocoding API.

## Inicio del frontend

Cuando cargue Next.js, debe llamar primero a:

```text
GET /api/v1/app/inicio
```

Ese endpoint indica si se muestra el selector de ciudad, la ciudad predeterminada, las ciudades disponibles, el radio de busqueda y el proveedor de mapas.

## Produccion

El proyecto ya puede desplegarse como una sola aplicacion:

- **Backend FastAPI**
- **Frontend estatico servido por FastAPI**
- **PostgreSQL/PostGIS**

En produccion:

- `/` sirve la aplicacion web
- `/health` sirve para monitoreo
- `/api-status` devuelve el estado JSON de la API

### Opcion recomendada: Render

En la raiz del repositorio ya queda incluido:

```text
render.yaml
```

Ese archivo prepara:

- una base de datos `meditrack-db`
- un servicio web `meditrack-app`
- instalacion de dependencias
- creacion de tablas al arrancar
- frontend servido desde el mismo despliegue

### Variables recomendadas

Usa como base:

```text
backend/.env.example
```

Valores clave:

```env
DEBUG=false
HABILITAR_DOCS=false
PROVEEDOR_GEOCODIFICACION=openstreetmap
SERVIR_FRONTEND=true
```

Si luego quieres Google Maps/Places:

```env
PROVEEDOR_GEOCODIFICACION=google
GOOGLE_MAPS_API_KEY=tu_api_key
```
