# MediTrack Frontend MVP

Frontend separado del backend para el MVP de MediTrack.

No requiere instalacion de Node ni Next para esta version minima. Es HTML, CSS y JavaScript conectado al backend FastAPI.

## Como usarlo

1. Levanta el backend:

```powershell
cd C:\Users\sarag\Documents\MediTrack\backend
uvicorn main:app --reload --port 8020
```

2. Abre el frontend:

```text
C:\Users\sarag\Documents\MediTrack\frontend\index.html
```

Tambien puedes servirlo con Python:

```powershell
cd C:\Users\sarag\Documents\MediTrack\frontend
python -m http.server 3000
```

Y abrir:

```text
http://127.0.0.1:3000
```

## Produccion

En produccion el frontend ya no necesita servidor aparte.

Ahora el backend FastAPI puede servir:

- `index.html`
- `static/styles.css`
- `static/app.js`

Cuando el frontend se sirve desde el mismo backend:

- usa automaticamente `window.location.origin` como API
- no depende de `127.0.0.1:8000`

Eso deja una sola URL publica para la aplicacion.

## Flujo del MVP

- Bienvenida inicial.
- Selector de ciudad.
- Opcion de ubicacion exacta.
- Busqueda de medicamentos con o sin tildes, mayusculas o minusculas.
- Mapa con Google embebido.
- Tres droguerias cercanas con distancia, precio, stock y disponibilidad.
