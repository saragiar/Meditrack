from pydantic_settings import BaseSettings
from pydantic import ConfigDict

class Configuracion(BaseSettings):
    # Base de Datos
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/meditrack"
    
    # Seguridad
    SECRET_KEY: str = "cambiar-esta-clave-en-produccion"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080
    
    # General
    APP_NAME: str = "MediTrack API"
    DEBUG: bool = True
    HABILITAR_DOCS: bool = False
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:3001,http://127.0.0.1:3000"
    PROVEEDOR_GEOCODIFICACION: str = "openstreetmap"
    GOOGLE_MAPS_API_KEY: str = ""
    CIUDAD_PREDETERMINADA: str = "bogota"
    MOSTRAR_SELECTOR_CIUDAD: bool = True
    RADIO_BUSQUEDA_KM: int = 10
    MAX_RESULTADOS_BUSQUEDA: int = 10
    SERVIR_FRONTEND: bool = True
    
    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8")

configuracion = Configuracion()


def obtener_origenes_cors() -> list[str]:
    origenes = [
        origen.strip()
        for origen in configuracion.CORS_ORIGINS.split(",")
        if origen.strip()
    ]
    if "null" not in origenes:
        origenes.append("null")
    return origenes
