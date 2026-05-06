from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.dependencias.autenticacion import verificar_admin
from app.config import configuracion
from app.crud.drogueria_crud import (
    actualizar_drogueria,
    crear_drogueria,
    depurar_droguerias_duplicadas,
    es_lugar_identificable,
    listar_droguerias,
    normalizar_lugar,
    obtener_drogueria_por_id,
    obtener_drogueria_por_place_id,
    obtener_o_crear_desde_lugar,
    recalcular_nombres_visibles,
)
from app.crud.inventario_crud import sembrar_inventario_demo_ciudad
from app.db.conexion import obtener_db
from app.models.drogueria_referencia import DrogueriaReferencia
from app.schemas.drogueria_esquema import DrogueriaActualizar, DrogueriaCrear, DrogueriaRespuesta
from app.services.buscador_droguerias import buscador_droguerias
from app.services.catalogo_droguerias import obtener_droguerias_curadas_ciudad, tiene_catalogo_curado
from app.services.ciudades import listar_ciudades, obtener_ciudad, obtener_ciudad_cercana

router = APIRouter()
GOOGLE_NOMBRES_EXCLUIDOS = ("doctor pet", "mascota", "mascotas", "veterin")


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


class RecalcularNombresSolicitud(BaseModel):
    forzar: bool = False


async def _obtener_lugares_para_ciudad(ciudad: dict, radio_km: float, limite: int, proveedor: str):
    if proveedor != "google" and tiene_catalogo_curado(ciudad["slug"]):
        return await obtener_droguerias_curadas_ciudad(ciudad, buscador_droguerias, limite)

    return await buscador_droguerias.buscar_farmacias_cercanas(
        ciudad["latitud"],
        ciudad["longitud"],
        radio_km,
        limite,
        proveedor,
    )


def _obtener_lugares_guardados_cercanos(db: Session, latitud: float, longitud: float, radio_km: float, limite: int):
    lugares = []

    for drogueria in db.query(DrogueriaReferencia).all():
        try:
            droga_lat = float(drogueria.latitud) if drogueria.latitud is not None else None
            droga_lon = float(drogueria.longitud) if drogueria.longitud is not None else None
        except (TypeError, ValueError):
            droga_lat = None
            droga_lon = None

        if droga_lat is None or droga_lon is None:
            continue

        distancia = buscador_droguerias.calcular_distancia(latitud, longitud, droga_lat, droga_lon)
        if distancia > radio_km:
            continue

        lugar = normalizar_lugar(
            {
                "id": drogueria.id,
                "place_id": drogueria.place_id,
                "nombre": drogueria.nombre_confirmado or drogueria.nombre_mostrar or drogueria.nombre,
                "nombre_mostrar": drogueria.nombre_confirmado or drogueria.nombre_mostrar,
                "nombre_confirmado": drogueria.nombre_confirmado,
                "direccion": drogueria.direccion_confirmada or drogueria.direccion,
                "direccion_confirmada": drogueria.direccion_confirmada,
                "estado_revision": drogueria.estado_revision,
                "telefono": drogueria.telefono,
                "latitud": str(droga_lat),
                "longitud": str(droga_lon),
                "distancia_km": round(distancia, 2),
                "fuente": drogueria.fuente or "base-datos",
            }
        )
        if es_lugar_identificable(lugar):
            lugares.append(lugar)

    lugares = _filtrar_lugares_clonados(lugares, latitud, longitud)
    lugares.sort(key=lambda item: item["distancia_km"])
    return lugares[:limite]


def _filtrar_lugares_clonados(lugares: list[dict], latitud: float, longitud: float):
    grupos: dict[tuple, list[dict]] = {}
    for lugar in lugares:
        try:
            clave = (round(float(lugar["latitud"]), 5), round(float(lugar["longitud"]), 5))
        except (TypeError, ValueError, KeyError):
            continue
        grupos.setdefault(clave, []).append(lugar)

    filtrados = []
    for grupo in grupos.values():
        if len(grupo) >= 3:
            todos_curados = all((item.get("fuente") or "").strip().lower() == "catalogo-curado" for item in grupo)
            distancia_centro = all(
                buscador_droguerias.calcular_distancia(
                    latitud,
                    longitud,
                    float(item["latitud"]),
                    float(item["longitud"]),
                ) <= 0.03
                for item in grupo
            )
            if todos_curados and distancia_centro:
                continue
        filtrados.extend(grupo)

    return filtrados if filtrados else lugares


async def _sincronizar_catalogo_curado_si_aplica(db: Session, ciudad: Optional[dict], limite: int):
    if not ciudad or not tiene_catalogo_curado(ciudad["slug"]):
        return

    lugares_curados = await obtener_droguerias_curadas_ciudad(
        ciudad,
        buscador_droguerias,
        max(limite, 25),
    )
    for lugar in lugares_curados:
        obtener_o_crear_desde_lugar(db, lugar)


async def _obtener_catalogo_curado_cercano(
    db: Session,
    ciudad: Optional[dict],
    latitud: float,
    longitud: float,
    radio_km: float,
    limite: int,
    guardar: bool,
):
    if not ciudad or not tiene_catalogo_curado(ciudad["slug"]):
        return []

    lugares_curados = await obtener_droguerias_curadas_ciudad(
        ciudad,
        buscador_droguerias,
        max(limite * 2, 25),
    )

    resultados = []
    for lugar in lugares_curados:
        try:
            lugar_lat = float(lugar["latitud"]) if lugar.get("latitud") is not None else None
            lugar_lon = float(lugar["longitud"]) if lugar.get("longitud") is not None else None
        except (TypeError, ValueError, KeyError):
            lugar_lat = None
            lugar_lon = None

        if lugar_lat is None or lugar_lon is None:
            continue

        distancia = buscador_droguerias.calcular_distancia(latitud, longitud, lugar_lat, lugar_lon)
        if distancia > radio_km:
            continue

        lugar_actualizado = {
            **lugar,
            "latitud": str(lugar_lat),
            "longitud": str(lugar_lon),
            "distancia_km": round(distancia, 2),
        }
        lugar_normalizado = normalizar_lugar(lugar_actualizado)
        if not es_lugar_identificable(lugar_normalizado):
            continue

        if guardar:
            drogueria = obtener_o_crear_desde_lugar(db, lugar_normalizado)
            resultados.append(
                normalizar_lugar(
                    {
                        "id": drogueria.id,
                        "place_id": drogueria.place_id,
                        "nombre": drogueria.nombre_confirmado or drogueria.nombre_mostrar or drogueria.nombre,
                        "nombre_mostrar": drogueria.nombre_confirmado or drogueria.nombre_mostrar,
                        "nombre_confirmado": drogueria.nombre_confirmado,
                        "direccion": drogueria.direccion_confirmada or drogueria.direccion,
                        "direccion_confirmada": drogueria.direccion_confirmada,
                        "estado_revision": drogueria.estado_revision,
                        "telefono": drogueria.telefono,
                        "latitud": drogueria.latitud,
                        "longitud": drogueria.longitud,
                        "distancia_km": round(distancia, 2),
                        "fuente": drogueria.fuente or "catalogo-curado",
                    }
                )
            )
        else:
            resultados.append(lugar_normalizado)

    resultados.sort(key=lambda item: item["distancia_km"])
    return resultados[:limite]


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
    proveedor_efectivo = (proveedor or configuracion.PROVEEDOR_GEOCODIFICACION).lower().strip()
    ciudad_cercana = obtener_ciudad_cercana(latitud, longitud)

    if proveedor_efectivo == "google":
        lugares_google = await buscador_droguerias.buscar_farmacias_cercanas(
            latitud,
            longitud,
            radio_km,
            limite,
            "google",
        )
        respuesta_google = []
        vistos_google = set()
        for lugar in lugares_google:
            lugar_normalizado = normalizar_lugar(lugar)
            nombre_limpio = (lugar_normalizado.get("nombre") or "").lower()
            if any(fragmento in nombre_limpio for fragmento in GOOGLE_NOMBRES_EXCLUIDOS):
                continue
            place_id = lugar_normalizado.get("place_id")
            if not place_id or place_id in vistos_google:
                continue
            vistos_google.add(place_id)
            respuesta_google.append(DrogueriaRespuesta(
                id=0,
                place_id=place_id,
                nombre=lugar_normalizado["nombre"],
                nombre_mostrar=lugar_normalizado.get("nombre_mostrar"),
                direccion=lugar_normalizado["direccion"],
                latitud=lugar_normalizado["latitud"],
                longitud=lugar_normalizado["longitud"],
                fuente="google",
                distancia_km=lugar_normalizado["distancia_km"],
            ))
        if respuesta_google:
            return respuesta_google

    lugares = []
    if proveedor_efectivo != "google":
        lugares = await _obtener_catalogo_curado_cercano(
            db,
            ciudad_cercana,
            latitud,
            longitud,
            radio_km,
            limite,
            guardar,
        )

    if not lugares:
        if guardar:
            await _sincronizar_catalogo_curado_si_aplica(db, ciudad_cercana, limite)

        lugares = _obtener_lugares_guardados_cercanos(db, latitud, longitud, radio_km, limite)

    if not lugares and proveedor_efectivo != "google" and ciudad_cercana and tiene_catalogo_curado(ciudad_cercana["slug"]):
        lugares = await obtener_droguerias_curadas_ciudad(ciudad_cercana, buscador_droguerias, limite)
    elif not lugares:
        lugares = await buscador_droguerias.buscar_farmacias_cercanas(latitud, longitud, radio_km, limite, proveedor_efectivo)
    respuesta = []
    for lugar in lugares:
        lugar_normalizado = normalizar_lugar(lugar)
        if not es_lugar_identificable(lugar_normalizado):
            continue
        drogueria = obtener_o_crear_desde_lugar(db, lugar_normalizado) if guardar else None
        respuesta.append(DrogueriaRespuesta(
            id=drogueria.id if drogueria else int(lugar_normalizado.get("id") or 0),
            place_id=lugar_normalizado["place_id"],
            nombre=drogueria.nombre if drogueria else lugar_normalizado["nombre"],
            direccion=drogueria.direccion if drogueria else lugar_normalizado["direccion"],
            latitud=lugar_normalizado["latitud"],
            longitud=lugar_normalizado["longitud"],
            fuente=lugar_normalizado["fuente"],
            distancia_km=lugar_normalizado["distancia_km"],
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

    lugares = await _obtener_lugares_para_ciudad(
        ciudad,
        datos.radio_km or ciudad["radio_busqueda_km"],
        datos.limite,
        proveedor,
    )
    lugares_filtrados = [normalizar_lugar(lugar) for lugar in lugares]
    lugares_filtrados = [lugar for lugar in lugares_filtrados if es_lugar_identificable(lugar)]

    nuevas = 0
    existentes = 0
    for lugar in lugares_filtrados:
        existe = obtener_drogueria_por_place_id(db, lugar["place_id"])
        obtener_o_crear_desde_lugar(db, lugar)
        if existe:
            existentes += 1
        else:
            nuevas += 1

    inventario_demo = sembrar_inventario_demo_ciudad(db, ciudad["slug"])

    return {
        "mensaje": f"Sincronizacion completada para {ciudad['nombre']}",
        "ciudad": ciudad["nombre"],
        "departamento": ciudad["departamento"],
        "proveedor": proveedor,
        "encontradas": len(lugares_filtrados),
        "nuevas": nuevas,
        "existentes": existentes,
        "inventario_demo": inventario_demo,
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
        lugares = await _obtener_lugares_para_ciudad(
            ciudad,
            datos.radio_km or ciudad["radio_busqueda_km"],
            datos.limite_por_ciudad,
            proveedor,
        )
        lugares_filtrados = [normalizar_lugar(lugar) for lugar in lugares]
        lugares_filtrados = [lugar for lugar in lugares_filtrados if es_lugar_identificable(lugar)]
        nuevas_ciudad = 0
        existentes_ciudad = 0

        for lugar in lugares_filtrados:
            existe = obtener_drogueria_por_place_id(db, lugar["place_id"])
            obtener_o_crear_desde_lugar(db, lugar)
            if existe:
                existentes_ciudad += 1
            else:
                nuevas_ciudad += 1

        inventario_demo = sembrar_inventario_demo_ciudad(db, ciudad["slug"])

        total_encontradas += len(lugares_filtrados)
        total_nuevas += nuevas_ciudad
        total_existentes += existentes_ciudad
        resumen.append({
            "ciudad": ciudad["nombre"],
            "departamento": ciudad["departamento"],
            "encontradas": len(lugares_filtrados),
            "nuevas": nuevas_ciudad,
            "existentes": existentes_ciudad,
            "inventario_demo": inventario_demo,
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

@router.post("/depurar-duplicados")
def depurar_duplicados(db: Session = Depends(obtener_db), admin=Depends(verificar_admin)):
    resultado = depurar_droguerias_duplicadas(db)
    return {
        "mensaje": "Depuracion de droguerias completada",
        **resultado,
    }


@router.post("/recalcular-nombres")
def recalcular_nombres(
    datos: RecalcularNombresSolicitud,
    db: Session = Depends(obtener_db),
    admin=Depends(verificar_admin),
):
    resultado = recalcular_nombres_visibles(db, datos.forzar)
    return {
        "mensaje": "Nombres visibles recalculados segun la direccion",
        **resultado,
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


