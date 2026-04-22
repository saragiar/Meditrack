from pydantic import BaseModel
from typing import Optional, List

class SolicitudBusqueda(BaseModel):
    consulta: str
    ciudad: Optional[str] = None
    latitud: Optional[float] = None
    longitud: Optional[float] = None
    ubicacion_texto: Optional[str] = None
    distancia_maxima_km: float = 5.0
    ordenar_por: Optional[str] = "balanceado"  # distancia, precio, disponibilidad, balanceado

class ResultadoDrogueria(BaseModel):
    id: Optional[int] = None
    place_id: Optional[str] = None
    nombre: str
    direccion: str
    telefono: Optional[str] = None
    latitud: Optional[str] = None
    longitud: Optional[str] = None
    distancia_km: Optional[float] = None
    precio: Optional[float] = None
    disponible: bool = False
    stock: int = 0
    lote: Optional[str] = None
    fecha_vencimiento: Optional[str] = None
    medicamento_id: Optional[int] = None
    medicamento_nombre: Optional[str] = None
    medicamento_generico: Optional[str] = None
    laboratorio: Optional[str] = None
    requiere_receta: Optional[bool] = None
    fuente: Optional[str] = None
    puntaje: Optional[float] = None

class RespuestaBusqueda(BaseModel):
    consulta: str
    ubicacion_procesada: Optional[str] = None
    resultados: List[ResultadoDrogueria]
    total: int
    mensaje: Optional[str] = None
    sugerencias: Optional[List[str]] = None

class RecomendacionResponse(BaseModel):
    consulta: str
    criterio: str
    mejor_opcion: Optional[ResultadoDrogueria] = None
    razon: Optional[str] = None
    alternativas: List[ResultadoDrogueria] = []
