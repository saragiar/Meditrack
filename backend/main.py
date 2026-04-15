from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import auth, busqueda, recomendaciones, medicamentos, inventario

app = FastAPI(
    title="MediTrack API",
    description="Plataforma inteligente para rastreo de medicamentos en droguerías",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def raiz():
    return {
        "mensaje": "MediTrack API funcionando correctamente",
        "version": "2.0.0",
        "estado": "online"
    }

@app.get("/health")
def salud():
    return {"estado": "saludable"}

app.include_router(auth.router, prefix="/api/v1/auth", tags=["Autenticación"])
app.include_router(busqueda.router, prefix="/api/v1/busqueda", tags=["Búsqueda"])
app.include_router(recomendaciones.router, prefix="/api/v1/recomendaciones", tags=["Recomendaciones"])
app.include_router(medicamentos.router, prefix="/api/v1/medicamentos", tags=["Medicamentos"])
app.include_router(inventario.router, prefix="/api/v1/inventario", tags=["Inventario"])