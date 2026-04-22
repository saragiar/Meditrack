from fastapi import APIRouter

from app.config import configuracion
from app.services.ciudades import listar_ciudades, obtener_ciudad

router = APIRouter()


@router.get("/inicio")
def inicio_frontend():
    ciudad_predeterminada = obtener_ciudad(configuracion.CIUDAD_PREDETERMINADA) or listar_ciudades()[0]
    return {
        "app": {
            "nombre": configuracion.APP_NAME,
            "version": "2.0.0",
            "estado": "online",
        },
        "widget_ciudad": {
            "mostrar": configuracion.MOSTRAR_SELECTOR_CIUDAD,
            "ciudad_predeterminada": ciudad_predeterminada,
            "ciudades": listar_ciudades(),
        },
        "busqueda": {
            "radio_busqueda_km": configuracion.RADIO_BUSQUEDA_KM,
            "max_resultados": configuracion.MAX_RESULTADOS_BUSQUEDA,
            "criterios_orden": ["balanceado", "distancia", "precio", "disponibilidad"],
        },
        "mapas": {
            "proveedor": configuracion.PROVEEDOR_GEOCODIFICACION,
            "requiere_api_key_frontend": configuracion.PROVEEDOR_GEOCODIFICACION == "google",
        },
    }
