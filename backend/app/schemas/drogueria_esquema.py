from typing import Optional

from pydantic import BaseModel


class DrogueriaCrear(BaseModel):
    place_id: str
    nombre: str
    nombre_mostrar: Optional[str] = None
    nombre_confirmado: Optional[str] = None
    direccion: str
    direccion_confirmada: Optional[str] = None
    estado_revision: Optional[str] = "pendiente"
    telefono: Optional[str] = None
    latitud: Optional[float] = None
    longitud: Optional[float] = None
    fuente: str = "manual"


class DrogueriaActualizar(BaseModel):
    nombre: Optional[str] = None
    nombre_mostrar: Optional[str] = None
    nombre_confirmado: Optional[str] = None
    direccion: Optional[str] = None
    direccion_confirmada: Optional[str] = None
    estado_revision: Optional[str] = None
    telefono: Optional[str] = None
    latitud: Optional[float] = None
    longitud: Optional[float] = None
    fuente: Optional[str] = None


class DrogueriaRespuesta(BaseModel):
    id: int
    place_id: str
    nombre: str
    nombre_mostrar: Optional[str] = None
    nombre_confirmado: Optional[str] = None
    direccion: str
    direccion_confirmada: Optional[str] = None
    estado_revision: Optional[str] = None
    telefono: Optional[str] = None
    latitud: Optional[str] = None
    longitud: Optional[str] = None
    fuente: Optional[str] = None
    distancia_km: Optional[float] = None

    class Config:
        from_attributes = True
