from typing import List, Optional

from pydantic import BaseModel


class CiudadRespuesta(BaseModel):
    slug: str
    nombre: str
    departamento: str
    pais: str = "Colombia"
    latitud: float
    longitud: float
    radio_busqueda_km: float


class ConfiguracionInicialRespuesta(BaseModel):
    mostrar_selector_ciudad: bool
    ciudad_predeterminada: CiudadRespuesta
    ciudades: List[CiudadRespuesta]
    proveedor_mapa: str
    radio_busqueda_km: int
    max_resultados_busqueda: int


class GeocodificacionRespuesta(BaseModel):
    latitud: Optional[float] = None
    longitud: Optional[float] = None
    nombre_mostrar: Optional[str] = None
