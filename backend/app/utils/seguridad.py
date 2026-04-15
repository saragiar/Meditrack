from passlib.context import CryptContext
from jose import jwt
from datetime import datetime, timedelta
from app.config import configuracion

contexto_encriptacion = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

def verificar_contraseña(contraseña_plana: str, contraseña_encriptada: str) -> bool:
    return contexto_encriptacion.verify(contraseña_plana, contraseña_encriptada)

def obtener_hash_contraseña(contraseña: str) -> str:
    return contexto_encriptacion.hash(contraseña)

def crear_token_acceso(datos: dict) -> str:
    datos_a_codificar = datos.copy()
    expiracion = datetime.utcnow() + timedelta(minutes=configuracion.ACCESS_TOKEN_EXPIRE_MINUTES)
    datos_a_codificar.update({"exp": expiracion})
    return jwt.encode(datos_a_codificar, configuracion.SECRET_KEY, algorithm=configuracion.ALGORITHM)