from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class MedicamentoCrear(BaseModel):
    nombre_comercial: str
    nombre_generico: str
    principio_activo: Optional[str] = None
    concentracion: Optional[str] = None
    forma_farmaceutica: Optional[str] = None
    laboratorio: Optional[str] = None
    presentacion: Optional[str] = None
    registro_sanitario: Optional[str] = None
    categoria: Optional[str] = None
    requiere_receta: bool = False
    descripcion: Optional[str] = None

class MedicamentoRespuesta(MedicamentoCrear):
    id: int
    fecha_creacion: Optional[datetime] = None  # ← CAMBIADO a datetime
    fecha_actualizacion: Optional[datetime] = None  # ← CAMBIADO a datetime
    
    class Config:
        from_attributes = True  # ← Permite convertir ORM a Pydantic