from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.crud.drogueria_crud import obtener_o_crear_desde_lugar
from app.crud.medicamento_crud import buscar_medicamentos
from app.models.drogueria_referencia import DrogueriaReferencia
from app.models.inventario import Inventario
from app.schemas.busqueda_esquema import ResultadoDrogueria, SolicitudBusqueda
from app.services.buscador_droguerias import buscador_droguerias
from app.services.ciudades import obtener_ciudad


def _float_o_none(valor):
    try:
        return float(valor) if valor is not None else None
    except (TypeError, ValueError):
        return None


def calcular_puntaje(disponible: bool, distancia_km: Optional[float], precio: Optional[float], max_distancia: float, max_precio: float) -> float:
    puntaje_disponibilidad = 1.0 if disponible else 0.0
    puntaje_distancia = 1 - (distancia_km / max_distancia) if distancia_km is not None and max_distancia else 0.5
    puntaje_precio = 1 - (precio / max_precio) if precio is not None and max_precio else 0.5
    return round((puntaje_disponibilidad * 0.45) + (puntaje_distancia * 0.35) + (puntaje_precio * 0.20), 4)


def ordenar_resultados(resultados: List[ResultadoDrogueria], criterio: str) -> List[ResultadoDrogueria]:
    disponibles_primero = lambda r: 0 if r.disponible else 1

    if criterio == "precio":
        return sorted(resultados, key=lambda r: (disponibles_primero(r), r.precio if r.precio is not None else float("inf")))
    if criterio == "distancia":
        return sorted(resultados, key=lambda r: (disponibles_primero(r), r.distancia_km if r.distancia_km is not None else float("inf")))
    if criterio == "disponibilidad":
        return sorted(resultados, key=lambda r: (disponibles_primero(r), -(r.stock or 0)))

    return sorted(resultados, key=lambda r: (disponibles_primero(r), -(r.puntaje or 0)))


async def resolver_ubicacion(solicitud: SolicitudBusqueda) -> Tuple[Optional[float], Optional[float], Optional[str]]:
    latitud = solicitud.latitud
    longitud = solicitud.longitud
    ubicacion_procesada = solicitud.ubicacion_texto

    if solicitud.ciudad and (latitud is None or longitud is None):
        ciudad = obtener_ciudad(solicitud.ciudad)
        if ciudad:
            latitud = ciudad["latitud"]
            longitud = ciudad["longitud"]
            ubicacion_procesada = f"{ciudad['nombre']}, {ciudad['departamento']}, Colombia"

    if solicitud.ubicacion_texto and (latitud is None or longitud is None):
        coordenadas = await buscador_droguerias.geocodificar_ubicacion(solicitud.ubicacion_texto)
        if coordenadas:
            latitud = coordenadas["latitud"]
            longitud = coordenadas["longitud"]
            ubicacion_procesada = coordenadas.get("nombre_mostrar")

    return latitud, longitud, ubicacion_procesada


async def buscar_disponibilidad(db: Session, solicitud: SolicitudBusqueda) -> Tuple[List[ResultadoDrogueria], Optional[str], List[str]]:
    latitud_usuario, longitud_usuario, ubicacion_procesada = await resolver_ubicacion(solicitud)
    medicamentos = buscar_medicamentos(db, solicitud.consulta)
    if not medicamentos:
        return [], ubicacion_procesada, []

    ids_medicamentos = [medicamento.id for medicamento in medicamentos]
    farmacias_cercanas = []

    if latitud_usuario is not None and longitud_usuario is not None:
        farmacias_cercanas = await buscador_droguerias.buscar_farmacias_cercanas(
            latitud_usuario,
            longitud_usuario,
            radio_km=solicitud.distancia_maxima_km,
            limite=25,
        )
        for farmacia in farmacias_cercanas:
            obtener_o_crear_desde_lugar(db, farmacia)

    inventarios = db.query(Inventario).filter(Inventario.medicamento_id.in_(ids_medicamentos)).all()
    resultados: List[ResultadoDrogueria] = []
    droguerias_con_resultado = set()

    for inventario in inventarios:
        drogueria = db.query(DrogueriaReferencia).filter(DrogueriaReferencia.id == inventario.drogueria_id).first()
        medicamento = next((m for m in medicamentos if m.id == inventario.medicamento_id), None)
        if not drogueria or not medicamento:
            continue

        distancia = None
        lat_drogueria = _float_o_none(drogueria.latitud)
        lon_drogueria = _float_o_none(drogueria.longitud)
        if latitud_usuario is not None and longitud_usuario is not None and lat_drogueria is not None and lon_drogueria is not None:
            distancia = round(buscador_droguerias.calcular_distancia(latitud_usuario, longitud_usuario, lat_drogueria, lon_drogueria), 2)
            if distancia > solicitud.distancia_maxima_km:
                continue

        disponible = bool(inventario.esta_disponible and inventario.cantidad_stock > 0)
        resultados.append(ResultadoDrogueria(
            id=drogueria.id,
            place_id=drogueria.place_id,
            nombre=drogueria.nombre,
            direccion=drogueria.direccion,
            telefono=drogueria.telefono,
            latitud=drogueria.latitud,
            longitud=drogueria.longitud,
            distancia_km=distancia,
            precio=inventario.precio,
            disponible=disponible,
            stock=inventario.cantidad_stock,
            lote=inventario.lote,
            fecha_vencimiento=str(inventario.fecha_vencimiento) if inventario.fecha_vencimiento else None,
            medicamento_id=medicamento.id,
            medicamento_nombre=medicamento.nombre_comercial,
            medicamento_generico=medicamento.nombre_generico,
            laboratorio=medicamento.laboratorio,
            requiere_receta=medicamento.requiere_receta,
            fuente=drogueria.fuente,
        ))
        droguerias_con_resultado.add(drogueria.place_id)

    for farmacia in farmacias_cercanas:
        if farmacia["place_id"] in droguerias_con_resultado:
            continue
        resultados.append(ResultadoDrogueria(
            place_id=farmacia["place_id"],
            nombre=farmacia["nombre"],
            direccion=farmacia["direccion"],
            latitud=farmacia["latitud"],
            longitud=farmacia["longitud"],
            distancia_km=farmacia["distancia_km"],
            disponible=False,
            stock=0,
            fuente=farmacia["fuente"],
            medicamento_id=medicamentos[0].id,
            medicamento_nombre=medicamentos[0].nombre_comercial,
            medicamento_generico=medicamentos[0].nombre_generico,
        ))

    max_distancia = max([r.distancia_km for r in resultados if r.distancia_km is not None], default=1) or 1
    max_precio = max([r.precio for r in resultados if r.precio is not None], default=1) or 1
    for resultado in resultados:
        resultado.puntaje = calcular_puntaje(resultado.disponible, resultado.distancia_km, resultado.precio, max_distancia, max_precio)

    resultados = ordenar_resultados(resultados, solicitud.ordenar_por or "balanceado")
    sugerencias = list({m.nombre_comercial for m in medicamentos if m.nombre_comercial} | {m.nombre_generico for m in medicamentos if m.nombre_generico})
    return resultados, ubicacion_procesada, sugerencias[:10]
