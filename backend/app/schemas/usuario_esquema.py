from pydantic import BaseModel, EmailStr
from typing import Optional

class UsuarioRegistro(BaseModel):
    correo_electronico: EmailStr
    nombre_completo: str
    contraseña: str
    rol: Optional[str] = "paciente"

class UsuarioLogin(BaseModel):
    correo_electronico: EmailStr
    contraseña: str

class UsuarioRespuesta(BaseModel):
    id: int
    correo_electronico: str
    nombre_completo: str
    rol: str
    
    class Config:
        from_attributes = True

class TokenRespuesta(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: UsuarioRespuesta