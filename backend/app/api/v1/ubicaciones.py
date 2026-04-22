from fastapi import APIRouter, HTTPException

from app.config import configuracion
from app.schemas.ubicacion_esquema import (
    CiudadRespuesta,
    ConfiguracionInicialRespuesta,
    GeocodificacionRespuesta,
)
from app.services.buscador_droguerias import buscador_droguerias
from app.services.ciudades import buscar_ciudades, listar_ciudades, obtener_ciudad

router = APIRouter()


@router.get("/configuracion-inicial", response_model=ConfiguracionInicialRespuesta)
def configuracion_inicial():
    ciudad_predeterminada = obtener_ciudad(configuracion.CIUDAD_PREDETERMINADA) or listar_ciudades()[0]
    return ConfiguracionInicialRespuesta(
        mostrar_selector_ciudad=configuracion.MOSTRAR_SELECTOR_CIUDAD,
        ciudad_predeterminada=ciudad_predeterminada,
        ciudades=listar_ciudades(),
        proveedor_mapa=configuracion.PROVEEDOR_GEOCODIFICACION,
        radio_busqueda_km=configuracion.RADIO_BUSQUEDA_KM,
        max_resultados_busqueda=configuracion.MAX_RESULTADOS_BUSQUEDA,
    )


@router.get("/ciudades", response_model=list[CiudadRespuesta])
def ciudades(consulta: str | None = None):
    return buscar_ciudades(consulta)


@router.get("/ciudades/{slug}", response_model=CiudadRespuesta)
def obtener_por_slug(slug: str):
    ciudad = obtener_ciudad(slug)
    if not ciudad:
        raise HTTPException(status_code=404, detail="Ciudad no encontrada")
    return ciudad


@router.get("/geocodificar", response_model=GeocodificacionRespuesta)
async def geocodificar(ubicacion_texto: str):
    coordenadas = await buscador_droguerias.geocodificar_ubicacion(ubicacion_texto)
    if not coordenadas:
        raise HTTPException(status_code=404, detail="No se pudo geocodificar la ubicacion")
    return coordenadas
