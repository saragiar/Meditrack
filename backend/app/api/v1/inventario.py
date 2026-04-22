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
from app.schemas.inventario_esquema import InventarioActualizar, InventarioRespuesta, InventarioSincronizar

router = APIRouter()


@router.get("/", response_model=List[InventarioRespuesta])
def listar_inventario(
    drogueria_id: int = None,
    medicamento_id: int = None,
    db: Session = Depends(obtener_db),
):
    return obtener_inventario(db, drogueria_id, medicamento_id)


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
