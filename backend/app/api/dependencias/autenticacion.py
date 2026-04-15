from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from app.config import configuracion

security = HTTPBearer()

def verificar_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, configuracion.SECRET_KEY, algorithms=[configuracion.ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Token inválido o expirado")

def verificar_admin(payload: dict = Depends(verificar_token)):
    if payload.get("rol") != "admin":
        raise HTTPException(status_code=403, detail="Se requieren permisos de administrador")
    return payload

def verificar_farmacia_o_admin(payload: dict = Depends(verificar_token)):
    rol = payload.get("rol")
    if rol not in ["admin", "farmacia"]:
        raise HTTPException(status_code=403, detail="Se requieren permisos de farmacia o administrador")
    return payload