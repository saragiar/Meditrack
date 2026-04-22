from typing import Optional

from geoalchemy2.elements import WKTElement
from sqlalchemy.orm import Session

from app.models.drogueria_referencia import DrogueriaReferencia
from app.schemas.drogueria_esquema import DrogueriaActualizar, DrogueriaCrear


def construir_punto(longitud: Optional[float], latitud: Optional[float]):
    if latitud is None or longitud is None:
        return None
    return WKTElement(f"POINT({longitud} {latitud})", srid=4326)


def obtener_drogueria_por_id(db: Session, drogueria_id: int):
    return db.query(DrogueriaReferencia).filter(DrogueriaReferencia.id == drogueria_id).first()


def obtener_drogueria_por_place_id(db: Session, place_id: str):
    return db.query(DrogueriaReferencia).filter(DrogueriaReferencia.place_id == place_id).first()


def listar_droguerias(db: Session, saltar: int = 0, limite: int = 100):
    return db.query(DrogueriaReferencia).offset(saltar).limit(limite).all()


def crear_drogueria(db: Session, datos: DrogueriaCrear):
    drogueria = DrogueriaReferencia(
        place_id=datos.place_id,
        nombre=datos.nombre,
        direccion=datos.direccion,
        telefono=datos.telefono,
        latitud=str(datos.latitud) if datos.latitud is not None else None,
        longitud=str(datos.longitud) if datos.longitud is not None else None,
        ubicacion=construir_punto(datos.longitud, datos.latitud),
        fuente=datos.fuente,
    )
    db.add(drogueria)
    db.commit()
    db.refresh(drogueria)
    return drogueria


def actualizar_drogueria(db: Session, drogueria_id: int, datos: DrogueriaActualizar):
    drogueria = obtener_drogueria_por_id(db, drogueria_id)
    if not drogueria:
        return None

    cambios = datos.model_dump(exclude_unset=True)
    for campo, valor in cambios.items():
        if campo in {"latitud", "longitud"} and valor is not None:
            setattr(drogueria, campo, str(valor))
        elif campo != "ubicacion":
            setattr(drogueria, campo, valor)

    latitud = float(drogueria.latitud) if drogueria.latitud else None
    longitud = float(drogueria.longitud) if drogueria.longitud else None
    drogueria.ubicacion = construir_punto(longitud, latitud)

    db.commit()
    db.refresh(drogueria)
    return drogueria


def obtener_o_crear_desde_lugar(db: Session, lugar: dict):
    drogueria = obtener_drogueria_por_place_id(db, lugar["place_id"])
    if drogueria:
        return drogueria

    datos = DrogueriaCrear(
        place_id=lugar["place_id"],
        nombre=lugar["nombre"],
        direccion=lugar["direccion"],
        telefono=lugar.get("telefono"),
        latitud=float(lugar["latitud"]) if lugar.get("latitud") is not None else None,
        longitud=float(lugar["longitud"]) if lugar.get("longitud") is not None else None,
        fuente=lugar.get("fuente", "openstreetmap"),
    )
    return crear_drogueria(db, datos)
