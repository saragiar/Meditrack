from pydantic_settings import BaseSettings
from pydantic import ConfigDict

class Configuracion(BaseSettings):
    # Base de Datos
    DATABASE_URL: str = "postgresql://postgres:Mafilu6002@localhost:5432/meditrack"
    
    # Seguridad
    SECRET_KEY: str = "mi-clave-secreta-para-jwt-cambiar-en-produccion"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080
    
    # General
    APP_NAME: str = "MediTrack API"
    DEBUG: bool = True
    PROVEEDOR_GEOCODIFICACION: str = "openstreetmap"
    RADIO_BUSQUEDA_KM: int = 10
    MAX_RESULTADOS_BUSQUEDA: int = 10
    
    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8")

configuracion = Configuracion()