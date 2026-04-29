from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1 import analitica, app as app_frontend, auth, busqueda, droguerias, inventario, medicamentos, recomendaciones, ubicaciones
from app.config import configuracion, obtener_origenes_cors

docs_url = "/docs" if configuracion.HABILITAR_DOCS else None
redoc_url = "/redoc" if configuracion.HABILITAR_DOCS else None
openapi_url = "/openapi.json" if configuracion.HABILITAR_DOCS else None

app = FastAPI(
    title="MediTrack API",
    description="Plataforma inteligente para rastreo de medicamentos en droguerias",
    version="2.0.0",
    docs_url=docs_url,
    redoc_url=redoc_url,
    openapi_url=openapi_url,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=obtener_origenes_cors(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
frontend_index = frontend_dir / "index.html"
frontend_static = frontend_dir / "static"

if configuracion.SERVIR_FRONTEND and frontend_static.exists():
    app.mount("/static", StaticFiles(directory=frontend_static), name="frontend-static")


def _estado_api():
    return {
        "mensaje": "MediTrack API funcionando correctamente",
        "version": "2.0.0",
        "estado": "online",
        "frontend": "Incluido en el despliegue" if configuracion.SERVIR_FRONTEND and frontend_index.exists() else "Usar carpeta frontend separada",
    }


@app.get("/", include_in_schema=False)
def raiz():
    if configuracion.SERVIR_FRONTEND and frontend_index.exists():
        return FileResponse(frontend_index)
    return _estado_api()


@app.get("/api-status")
def estado_api():
    return _estado_api()


@app.get("/health")
def salud():
    return {"estado": "saludable"}


app.include_router(app_frontend.router, prefix="/api/v1/app", tags=["App"])
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Autenticacion"])
app.include_router(busqueda.router, prefix="/api/v1/busqueda", tags=["Busqueda"])
app.include_router(recomendaciones.router, prefix="/api/v1/recomendaciones", tags=["Recomendaciones"])
app.include_router(medicamentos.router, prefix="/api/v1/medicamentos", tags=["Medicamentos"])
app.include_router(inventario.router, prefix="/api/v1/inventario", tags=["Inventario"])
app.include_router(droguerias.router, prefix="/api/v1/droguerias", tags=["Droguerias"])
app.include_router(analitica.router, prefix="/api/v1/analitica", tags=["Analitica"])
app.include_router(ubicaciones.router, prefix="/api/v1/ubicaciones", tags=["Ubicaciones"])
