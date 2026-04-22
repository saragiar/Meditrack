from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import configuracion
from app.db.conexion import obtener_db
from app.schemas.busqueda_esquema import RespuestaBusqueda, SolicitudBusqueda
from app.services.motor_busqueda import buscar_disponibilidad

router = APIRouter()


@router.post("/medicamentos", response_model=RespuestaBusqueda)
async def buscar_medicamentos(solicitud: SolicitudBusqueda, db: Session = Depends(obtener_db)):
    """
    Busca por nombre comercial o generico, calcula distancia, disponibilidad y precio.
    """
    resultados, ubicacion_procesada, sugerencias = await buscar_disponibilidad(db, solicitud)
    resultados = resultados[:configuracion.MAX_RESULTADOS_BUSQUEDA]

    if not resultados:
        mensaje = "No se encontraron medicamentos o droguerias cercanas con esa consulta"
    else:
        disponibles = len([r for r in resultados if r.disponible])
        ciudad = f" en {solicitud.ciudad}" if solicitud.ciudad else ""
        mensaje = f"Se encontraron {len(resultados)} droguerias cercanas{ciudad}; {disponibles} con disponibilidad inmediata"

    return RespuestaBusqueda(
        consulta=solicitud.consulta,
        ubicacion_procesada=ubicacion_procesada,
        resultados=resultados,
        total=len(resultados),
        mensaje=mensaje,
        sugerencias=sugerencias,
    )
