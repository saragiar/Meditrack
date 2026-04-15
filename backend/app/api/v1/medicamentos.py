from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.db.conexion import obtener_db
from app.schemas.medicamento_esquema import MedicamentoCrear, MedicamentoRespuesta
from app.crud.medicamento_crud import (
    obtener_medicamentos, obtener_medicamento_por_id, crear_medicamento,
    actualizar_medicamento, eliminar_medicamento, buscar_medicamentos
)
from app.api.dependencias.autenticacion import verificar_admin

router = APIRouter()

@router.get("/", response_model=List[MedicamentoRespuesta])
def listar_medicamentos(saltar: int = 0, limite: int = 100, db: Session = Depends(obtener_db)):
    return obtener_medicamentos(db, saltar, limite)

@router.get("/buscar")
def buscar(query: str, db: Session = Depends(obtener_db)):
    medicamentos = buscar_medicamentos(db, query)
    return {"resultados": medicamentos, "total": len(medicamentos)}

@router.get("/{medicamento_id}", response_model=MedicamentoRespuesta)
def obtener_medicamento(medicamento_id: int, db: Session = Depends(obtener_db)):
    medicamento = obtener_medicamento_por_id(db, medicamento_id)
    if not medicamento:
        raise HTTPException(status_code=404, detail="Medicamento no encontrado")
    return medicamento

@router.post("/", response_model=MedicamentoRespuesta, status_code=status.HTTP_201_CREATED)
def crear_nuevo_medicamento(
    medicamento: MedicamentoCrear, 
    db: Session = Depends(obtener_db), 
    admin=Depends(verificar_admin)
):
    return crear_medicamento(db, medicamento)

@router.put("/{medicamento_id}", response_model=MedicamentoRespuesta)
def actualizar_medicamento_existente(
    medicamento_id: int, 
    medicamento: MedicamentoCrear, 
    db: Session = Depends(obtener_db), 
    admin=Depends(verificar_admin)
):
    resultado = actualizar_medicamento(db, medicamento_id, medicamento)
    if not resultado:
        raise HTTPException(status_code=404, detail="Medicamento no encontrado")
    return resultado

@router.delete("/{medicamento_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_medicamento_existente(
    medicamento_id: int, 
    db: Session = Depends(obtener_db), 
    admin=Depends(verificar_admin)
):
    if not eliminar_medicamento(db, medicamento_id):
        raise HTTPException(status_code=404, detail="Medicamento no encontrado")