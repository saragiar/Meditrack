from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class InventarioActualizar(BaseModel):
    cantidad_stock: int
    precio: Optional[float] = None
    lote: Optional[str] = None
    fecha_vencimiento: Optional[datetime] = None

class InventarioRespuesta(BaseModel):
    id: int
    drogueria_id: int
    medicamento_id: int
    lote: Optional[str] = None
    fecha_vencimiento: Optional[datetime] = None
    cantidad_stock: int
    precio: Optional[float] = None
    esta_disponible: bool
    ultima_actualizacion: Optional[datetime] = None
    
    class Config:
        from_attributes = True

class InventarioSincronizar(BaseModel):
    place_id: Optional[str] = None
    drogueria_id: Optional[int] = None
    medicamento_id: int
    cantidad: int
    precio: Optional[float] = None
    lote: Optional[str] = None
    fecha_vencimiento: Optional[datetime] = None
