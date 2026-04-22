from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.dependencias.autenticacion import verificar_admin
from app.config import configuracion
from app.crud.drogueria_crud import (
    actualizar_drogueria,
    crear_drogueria,
    listar_droguerias,
    obtener_drogueria_por_id,
    obtener_drogueria_por_place_id,
    obtener_o_crear_desde_lugar,
)
from app.db.conexion import obtener_db
from app.schemas.drogueria_esquema import DrogueriaActualizar, DrogueriaCrear, DrogueriaRespuesta
from app.services.buscador_droguerias import buscador_droguerias
from app.services.ciudades import listar_ciudades, obtener_ciudad

router = APIRouter()


class SincronizarColombiaSolicitud(BaseModel):
    ciudades: Optional[List[str]] = None
    limite_por_ciudad: int = Field(default=20, ge=1, le=60)
    radio_km: Optional[float] = Field(default=None, ge=1, le=50)
    proveedor: str = "google"


class SincronizarCiudadSolicitud(BaseModel):
    ciudad: str
    limite: int = Field(default=20, ge=1, le=60)
    radio_km: Optional[float] = Field(default=None, ge=1, le=50)
    proveedor: str = "google"


@router.get("/", response_model=List[DrogueriaRespuesta])
def listar(saltar: int = 0, limite: int = 100, db: Session = Depends(obtener_db)):
    return listar_droguerias(db, saltar, limite)


@router.get("/cercanas", response_model=List[DrogueriaRespuesta])
async def buscar_cercanas(
    latitud: float,
    longitud: float,
    radio_km: float = 5.0,
    limite: int = 15,
    proveedor: str | None = None,
    guardar: bool = True,
    db: Session = Depends(obtener_db),
):
    lugares = await buscador_droguerias.buscar_farmacias_cercanas(latitud, longitud, radio_km, limite, proveedor)
    respuesta = []
    for lugar in lugares:
        drogueria = obtener_o_crear_desde_lugar(db, lugar) if guardar else None
        respuesta.append(DrogueriaRespuesta(
            id=drogueria.id if drogueria else 0,
            place_id=lugar["place_id"],
            nombre=lugar["nombre"],
            direccion=lugar["direccion"],
            latitud=lugar["latitud"],
            longitud=lugar["longitud"],
            fuente=lugar["fuente"],
            distancia_km=lugar["distancia_km"],
        ))
    return respuesta


@router.post("/sincronizar-ciudad")
async def sincronizar_ciudad(datos: SincronizarCiudadSolicitud, db: Session = Depends(obtener_db)):
    proveedor = datos.proveedor.lower().strip()
    if proveedor == "google" and not configuracion.GOOGLE_MAPS_API_KEY:
        raise HTTPException(status_code=400, detail="Configura GOOGLE_MAPS_API_KEY en backend/.env")

    ciudad = obtener_ciudad(datos.ciudad)
    if not ciudad:
        raise HTTPException(status_code=400, detail=f"Ciudad no soportada: {datos.ciudad}")

    lugares = await buscador_droguerias.buscar_farmacias_cercanas(
        ciudad["latitud"],
        ciudad["longitud"],
        datos.radio_km or ciudad["radio_busqueda_km"],
        datos.limite,
        proveedor,
    )

    nuevas = 0
    existentes = 0
    for lugar in lugares:
        existe = obtener_drogueria_por_place_id(db, lugar["place_id"])
        obtener_o_crear_desde_lugar(db, lugar)
        if existe:
            existentes += 1
        else:
            nuevas += 1

    return {
        "mensaje": f"Sincronizacion completada para {ciudad['nombre']}",
        "ciudad": ciudad["nombre"],
        "departamento": ciudad["departamento"],
        "proveedor": proveedor,
        "encontradas": len(lugares),
        "nuevas": nuevas,
        "existentes": existentes,
    }


@router.post("/sincronizar-colombia")
async def sincronizar_colombia(datos: SincronizarColombiaSolicitud, db: Session = Depends(obtener_db)):
    proveedor = datos.proveedor.lower().strip()
    if proveedor == "google" and not configuracion.GOOGLE_MAPS_API_KEY:
        raise HTTPException(
            status_code=400,
            detail="Configura GOOGLE_MAPS_API_KEY y PROVEEDOR_GEOCODIFICACION=google en backend/.env",
        )

    if datos.ciudades:
        ciudades = []
        for valor in datos.ciudades:
            ciudad = obtener_ciudad(valor)
            if not ciudad:
                raise HTTPException(status_code=400, detail=f"Ciudad no soportada: {valor}")
            ciudades.append(ciudad)
    else:
        ciudades = listar_ciudades()

    total_encontradas = 0
    total_nuevas = 0
    total_existentes = 0
    resumen = []

    for ciudad in ciudades:
        lugares = await buscador_droguerias.buscar_farmacias_cercanas(
            ciudad["latitud"],
            ciudad["longitud"],
            datos.radio_km or ciudad["radio_busqueda_km"],
            datos.limite_por_ciudad,
            proveedor,
        )
        nuevas_ciudad = 0
        existentes_ciudad = 0

        for lugar in lugares:
            existe = obtener_drogueria_por_place_id(db, lugar["place_id"])
            obtener_o_crear_desde_lugar(db, lugar)
            if existe:
                existentes_ciudad += 1
            else:
                nuevas_ciudad += 1

        total_encontradas += len(lugares)
        total_nuevas += nuevas_ciudad
        total_existentes += existentes_ciudad
        resumen.append({
            "ciudad": ciudad["nombre"],
            "departamento": ciudad["departamento"],
            "encontradas": len(lugares),
            "nuevas": nuevas_ciudad,
            "existentes": existentes_ciudad,
        })

    return {
        "mensaje": "Sincronizacion de droguerias completada",
        "proveedor": proveedor,
        "ciudades_procesadas": len(ciudades),
        "total_encontradas": total_encontradas,
        "total_nuevas": total_nuevas,
        "total_existentes": total_existentes,
        "resumen": resumen,
    }


@router.get("/{drogueria_id}", response_model=DrogueriaRespuesta)
def obtener(drogueria_id: int, db: Session = Depends(obtener_db)):
    drogueria = obtener_drogueria_por_id(db, drogueria_id)
    if not drogueria:
        raise HTTPException(status_code=404, detail="Drogueria no encontrada")
    return drogueria


@router.post("/", response_model=DrogueriaRespuesta, status_code=status.HTTP_201_CREATED)
def crear(datos: DrogueriaCrear, db: Session = Depends(obtener_db), admin=Depends(verificar_admin)):
    if obtener_drogueria_por_place_id(db, datos.place_id):
        raise HTTPException(status_code=400, detail="Ya existe una drogueria con ese place_id")
    return crear_drogueria(db, datos)


@router.put("/{drogueria_id}", response_model=DrogueriaRespuesta)
def actualizar(
    drogueria_id: int,
    datos: DrogueriaActualizar,
    db: Session = Depends(obtener_db),
    admin=Depends(verificar_admin),
):
    drogueria = actualizar_drogueria(db, drogueria_id, datos)
    if not drogueria:
        raise HTTPException(status_code=404, detail="Drogueria no encontrada")
    return drogueria
