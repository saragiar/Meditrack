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

## Flujo del MVP

- Bienvenida inicial.
- Selector de ciudad.
- Opcion de ubicacion exacta.
- Busqueda de medicamentos con o sin tildes, mayusculas o minusculas.
- Mapa con OpenStreetMap.
- Tres droguerias cercanas con distancia, precio, stock y disponibilidad.
