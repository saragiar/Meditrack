from math import asin, cos, radians, sin, sqrt
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencias.autenticacion import verificar_farmacia_o_admin
from app.crud.inventario_crud import (
    actualizar_stock,
    obtener_inventario,
    obtener_inventario_por_id,
    obtener_o_crear_inventario,
)
from app.crud.medicamento_crud import obtener_medicamento_por_id
from app.db.conexion import obtener_db
from app.models.drogueria_referencia import DrogueriaReferencia
from app.models.inventario import Inventario
from app.models.medicamento import Medicamento
from app.schemas.inventario_esquema import InventarioActualizar, InventarioRespuesta, InventarioSincronizar
from app.services.ciudades import obtener_ciudad

router = APIRouter()


def _distancia_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radio = 6371
    lat1_rad = radians(lat1)
    lat2_rad = radians(lat2)
    delta_lat = radians(lat2 - lat1)
    delta_lon = radians(lon2 - lon1)
    a = sin(delta_lat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon / 2) ** 2
    c = 2 * asin(sqrt(a))
    return radio * c


@router.get("/", response_model=List[InventarioRespuesta])
def listar_inventario(
    drogueria_id: int = None,
    medicamento_id: int = None,
    db: Session = Depends(obtener_db),
):
    return obtener_inventario(db, drogueria_id, medicamento_id)


@router.get("/resumen")
def listar_inventario_resumen(
    saltar: int = 0,
    limite: int = 30,
    db: Session = Depends(obtener_db),
    usuario_actual=Depends(verificar_farmacia_o_admin),
):
    registros = (
        db.query(Inventario, Medicamento, DrogueriaReferencia)
        .join(Medicamento, Medicamento.id == Inventario.medicamento_id)
        .join(DrogueriaReferencia, DrogueriaReferencia.id == Inventario.drogueria_id)
        .offset(saltar)
        .limit(limite)
        .all()
    )

    return [
        {
            "id": inventario.id,
            "cantidad_stock": inventario.cantidad_stock,
            "precio": inventario.precio,
            "lote": inventario.lote,
            "esta_disponible": inventario.esta_disponible,
            "ultima_actualizacion": inventario.ultima_actualizacion,
            "medicamento": {
                "id": medicamento.id,
                "nombre_comercial": medicamento.nombre_comercial,
                "nombre_generico": medicamento.nombre_generico,
                "concentracion": medicamento.concentracion,
            },
            "drogueria": {
                "id": drogueria.id,
                "nombre": drogueria.nombre,
                "direccion": drogueria.direccion,
            },
        }
        for inventario, medicamento, drogueria in registros
    ]


@router.get("/disponibles")
def listar_medicamentos_disponibles(
    ciudad: str = None,
    latitud: float = None,
    longitud: float = None,
    radio_km: float = 10,
    limite: int = 60,
    db: Session = Depends(obtener_db),
):
    if (latitud is None or longitud is None) and ciudad:
        ciudad_info = obtener_ciudad(ciudad)
        if ciudad_info:
            latitud = float(ciudad_info["latitud"])
            longitud = float(ciudad_info["longitud"])
            radio_km = float(ciudad_info.get("radio_busqueda_km") or radio_km)

    registros = (
        db.query(Inventario, Medicamento, DrogueriaReferencia)
        .join(Medicamento, Medicamento.id == Inventario.medicamento_id)
        .join(DrogueriaReferencia, DrogueriaReferencia.id == Inventario.drogueria_id)
        .filter(Inventario.esta_disponible == True, Inventario.cantidad_stock > 0)
        .all()
    )

    agregados = {}
    for inventario, medicamento, drogueria in registros:
        try:
            droga_lat = float(drogueria.latitud) if drogueria.latitud is not None else None
            droga_lon = float(drogueria.longitud) if drogueria.longitud is not None else None
        except (TypeError, ValueError):
            droga_lat = None
            droga_lon = None

        if latitud is not None and longitud is not None:
            if droga_lat is None or droga_lon is None:
                continue
            distancia = _distancia_km(float(latitud), float(longitud), droga_lat, droga_lon)
            if distancia > radio_km:
                continue
        else:
            distancia = None

        actual = agregados.get(medicamento.id)
        if not actual:
            actual = {
                "medicamento_id": medicamento.id,
                "nombre_comercial": medicamento.nombre_comercial,
                "nombre_generico": medicamento.nombre_generico,
                "concentracion": medicamento.concentracion,
                "forma_farmaceutica": medicamento.forma_farmaceutica,
                "total_droguerias": 0,
                "stock_total": 0,
                "precio_desde": inventario.precio,
                "distancia_min_km": distancia,
            }
            agregados[medicamento.id] = actual

        actual["total_droguerias"] += 1
        actual["stock_total"] += inventario.cantidad_stock or 0
        if inventario.precio is not None:
            if actual["precio_desde"] is None or inventario.precio < actual["precio_desde"]:
                actual["precio_desde"] = inventario.precio
        if distancia is not None:
            if actual["distancia_min_km"] is None or distancia < actual["distancia_min_km"]:
                actual["distancia_min_km"] = round(distancia, 2)

    resultados = sorted(
        agregados.values(),
        key=lambda item: (
            -(item["total_droguerias"] or 0),
            item["precio_desde"] if item["precio_desde"] is not None else 999999999,
            item["nombre_comercial"] or "",
        ),
    )[:limite]

    return {
        "ciudad": ciudad,
        "total": len(resultados),
        "resultados": resultados,
    }


@router.get("/{inventario_id}", response_model=InventarioRespuesta)
def obtener_inventario_item(inventario_id: int, db: Session = Depends(obtener_db)):
    inventario = obtener_inventario_por_id(db, inventario_id)
    if not inventario:
        raise HTTPException(status_code=404, detail="Item de inventario no encontrado")
    return inventario


@router.put("/{inventario_id}")
def actualizar_inventario_item(
    inventario_id: int,
    actualizacion: InventarioActualizar,
    razon: str = "Actualizacion manual",
    db: Session = Depends(obtener_db),
    usuario_actual=Depends(verificar_farmacia_o_admin),
):
    resultado = actualizar_stock(
        db,
        inventario_id,
        actualizacion.cantidad_stock,
        actualizacion.precio,
        actualizacion.lote,
        actualizacion.fecha_vencimiento,
        razon,
        usuario_actual.get("usuario_id"),
    )
    if not resultado:
        raise HTTPException(status_code=404, detail="Item de inventario no encontrado")
    return {"mensaje": "Inventario actualizado correctamente", "item": resultado}


@router.post("/sincronizar", status_code=status.HTTP_201_CREATED)
def sincronizar_inventario(
    datos: InventarioSincronizar,
    db: Session = Depends(obtener_db),
    usuario_actual=Depends(verificar_farmacia_o_admin),
):
    if not datos.place_id and not datos.drogueria_id:
        raise HTTPException(
            status_code=400,
            detail="Debes enviar drogueria_id o place_id para sincronizar inventario",
        )

    drogueria = None
    if datos.drogueria_id:
        drogueria = db.query(DrogueriaReferencia).filter(DrogueriaReferencia.id == datos.drogueria_id).first()
        if not drogueria:
            raise HTTPException(status_code=404, detail="Drogueria no encontrada")

    if not drogueria and datos.place_id:
        drogueria = db.query(DrogueriaReferencia).filter(DrogueriaReferencia.place_id == datos.place_id).first()

    if not drogueria and datos.place_id:
        drogueria = DrogueriaReferencia(
            place_id=datos.place_id,
            nombre=f"Drogueria {datos.place_id[:8]}",
            direccion="Direccion por confirmar",
        )
        db.add(drogueria)
        db.commit()
        db.refresh(drogueria)

    medicamento = obtener_medicamento_por_id(db, datos.medicamento_id)
    if not medicamento:
        raise HTTPException(status_code=404, detail="Medicamento no encontrado")

    inventario = obtener_o_crear_inventario(db, drogueria.id, datos.medicamento_id)
    resultado = actualizar_stock(
        db,
        inventario.id,
        datos.cantidad,
        datos.precio,
        datos.lote,
        datos.fecha_vencimiento,
        "Sincronizacion desde drogueria",
        usuario_actual.get("usuario_id"),
    )

    return {"mensaje": "Inventario sincronizado correctamente", "item": resultado}
