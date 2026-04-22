from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.conexion import obtener_db
from app.schemas.busqueda_esquema import RecomendacionResponse, SolicitudBusqueda
from app.services.motor_busqueda import buscar_disponibilidad, ordenar_resultados

router = APIRouter()


@router.post("/mejor-opcion", response_model=RecomendacionResponse)
async def recomendar_mejor_opcion(
    solicitud: SolicitudBusqueda,
    criterio: str = "balanceado",
    db: Session = Depends(obtener_db),
):
    """
    Recomienda segun: cercana, barata, disponibilidad o balanceado.
    """
    solicitud.ordenar_por = {
        "cercana": "distancia",
        "barata": "precio",
        "disponibilidad": "disponibilidad",
        "balanceado": "balanceado",
    }.get(criterio, "balanceado")

    resultados, _, _ = await buscar_disponibilidad(db, solicitud)
    disponibles = [resultado for resultado in resultados if resultado.disponible]
    candidatos = disponibles or resultados

    if not candidatos:
        return RecomendacionResponse(
            consulta=solicitud.consulta,
            criterio=criterio,
            mejor_opcion=None,
            razon="No se encontraron opciones para recomendar",
            alternativas=[],
        )

    candidatos = ordenar_resultados(candidatos, solicitud.ordenar_por)
    mejor_opcion = candidatos[0]

    razones = {
        "cercana": "Es la drogueria disponible mas cercana a tu ubicacion",
        "barata": "Es la opcion disponible con menor precio registrado",
        "disponibilidad": "Tiene disponibilidad inmediata y buen nivel de stock",
        "balanceado": "Tiene la mejor relacion entre disponibilidad, distancia y precio",
    }

    if not disponibles:
        razon = "No hay stock confirmado; se muestra la drogueria cercana mas relevante"
    else:
        razon = razones.get(criterio, razones["balanceado"])

    alternativas = [r for r in candidatos[1:4]]

    return RecomendacionResponse(
        consulta=solicitud.consulta,
        criterio=criterio,
        mejor_opcion=mejor_opcion,
        razon=razon,
        alternativas=alternativas,
    )
