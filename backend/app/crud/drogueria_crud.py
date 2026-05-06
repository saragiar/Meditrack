import re
import unicodedata
from typing import Optional

from geoalchemy2.elements import WKTElement
from sqlalchemy.orm import Session

from app.models.inventario import Inventario
from app.models.movimiento_inventario import MovimientoInventario
from app.models.drogueria_referencia import DrogueriaReferencia
from app.schemas.drogueria_esquema import DrogueriaActualizar, DrogueriaCrear


MOJIBAKE_REEMPLAZOS = {
    "\u00c3\u00a1": "\u00e1",
    "\u00c3\u00a9": "\u00e9",
    "\u00c3\u00ad": "\u00ed",
    "\u00c3\u00b3": "\u00f3",
    "\u00c3\u00ba": "\u00fa",
    "\u00c3\u0081": "\u00c1",
    "\u00c3\u0089": "\u00c9",
    "\u00c3\u008d": "\u00cd",
    "\u00c3\u0093": "\u00d3",
    "\u00c3\u009a": "\u00da",
    "\u00c3\u00b1": "\u00f1",
    "\u00c3\u0091": "\u00d1",
}

NOMBRES_GENERICOS = {
    "drogueria",
    "droguerias",
    "farmacia",
    "farmacias",
    "drugstore",
}

TOKENS_IRRELEVANTES = {
    "osm",
    "node",
    "way",
    "relation",
    "farm",
    "pharmacy",
    "drugstore",
    "store",
    "drogueria",
    "droguerias",
    "farmacia",
    "farmacias",
    "drugueria",
    "drugueri",
}

CADENAS_RECONOCIBLES = [
    "cruz verde",
    "farmatodo",
    "la rebaja",
    "pasteur",
    "cafam",
    "colsubsidio",
    "copidrogas",
]


def construir_punto(longitud: Optional[float], latitud: Optional[float]):
    if latitud is None or longitud is None:
        return None
    return WKTElement(f"POINT({longitud} {latitud})", srid=4326)


def reparar_texto(texto: Optional[str]) -> str:
    valor = str(texto or "").strip()
    for origen, destino in MOJIBAKE_REEMPLAZOS.items():
        valor = valor.replace(origen, destino)
    return re.sub(r"\s+", " ", valor).strip()


def simplificar_texto(texto: Optional[str]) -> str:
    reparado = reparar_texto(texto).lower()
    sin_tildes = unicodedata.normalize("NFD", reparado)
    sin_tildes = "".join(caracter for caracter in sin_tildes if unicodedata.category(caracter) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", sin_tildes).strip()


def capitalizar_frase(texto: Optional[str]) -> str:
    valor = reparar_texto(texto)
    if not valor:
        return ""
    return " ".join(palabra.capitalize() for palabra in valor.split())


def es_nombre_generico(nombre: Optional[str]) -> bool:
    simple = simplificar_texto(nombre)
    if not simple:
        return True
    if simple in NOMBRES_GENERICOS:
        return True

    palabras = simple.split()
    if len(palabras) <= 2 and all(palabra in NOMBRES_GENERICOS for palabra in palabras):
        return True
    if simple.startswith("drogueria ") and len(palabras) <= 2:
        return True
    return False


def nombre_desde_place_id(place_id: Optional[str]) -> str:
    tokens = re.split(r"[_\-]+", simplificar_texto(place_id))
    relevantes = [token for token in tokens if token and token not in TOKENS_IRRELEVANTES and not token.isdigit()]
    if not relevantes:
        return "Drogueria"

    if len(relevantes) >= 2 and relevantes[0] in {"cruz", "farmatodo", "pasteur"}:
        return capitalizar_frase(" ".join(relevantes[:2]))

    return capitalizar_frase(" ".join(relevantes[:3]))


def referencia_desde_direccion(direccion: Optional[str], place_id: Optional[str]) -> str:
    texto = reparar_texto(direccion)
    if texto and simplificar_texto(texto) not in {"direccion por confirmar", "direccion no disponible"}:
        partes = [parte.strip() for parte in texto.split(",") if parte.strip()]
        if len(partes) >= 2:
            return capitalizar_frase(partes[1])
        if partes:
            return capitalizar_frase(partes[0])

    tokens = re.split(r"[_\-]+", simplificar_texto(place_id))
    relevantes = [token for token in tokens if token and token not in TOKENS_IRRELEVANTES and not token.isdigit()]
    if len(relevantes) >= 2:
        return capitalizar_frase(" ".join(relevantes[-2:]))
    if relevantes:
        return capitalizar_frase(relevantes[-1])
    return "Sede principal"


def ciudad_desde_direccion(direccion: Optional[str]) -> str:
    texto = reparar_texto(direccion)
    if not texto:
        return ""
    if simplificar_texto(texto) in {"direccion por confirmar", "direccion no disponible"}:
        return ""
    partes = [capitalizar_frase(parte.strip()) for parte in texto.split(",") if parte.strip()]
    ciudades_prioridad = {
        "Bogota",
        "Medellin",
        "Cali",
        "Marinilla",
        "Envigado",
        "Itagui",
        "Sabaneta",
        "Bello",
        "Rionegro",
        "Chapinero",
        "Poblado",
    }
    for parte in partes:
        if parte in ciudades_prioridad:
            return parte
    return partes[2] if len(partes) >= 3 else (partes[1] if len(partes) >= 2 else (partes[0] if partes else ""))


def cadena_desde_nombre(nombre: Optional[str], place_id: Optional[str]) -> str:
    nombre_limpio = simplificar_texto(nombre)
    place_limpio = simplificar_texto(place_id)
    for cadena in CADENAS_RECONOCIBLES:
        if cadena in nombre_limpio or cadena in place_limpio:
            return capitalizar_frase(cadena)

    nombre_normalizado = normalizar_nombre(nombre, None, place_id)
    if not es_nombre_generico(nombre_normalizado):
        return nombre_normalizado
    return "Drogueria"


def nombre_mostrar_desde_lugar(nombre: Optional[str], direccion: Optional[str], place_id: Optional[str]) -> str:
    ciudad = ciudad_desde_direccion(direccion)
    cadena = cadena_desde_nombre(nombre, place_id)
    referencia = referencia_desde_direccion(direccion, place_id)
    if simplificar_texto(referencia) in {"direccion por confirmar", "direccion no disponible"}:
        referencia = ""
    piezas = []
    for pieza in [ciudad, cadena, referencia]:
        if pieza and simplificar_texto(pieza) not in {simplificar_texto(valor) for valor in piezas}:
            piezas.append(pieza)
    return " - ".join(piezas) if piezas else cadena


def nombre_mostrar_es_automatico(nombre_mostrar: Optional[str], nombre: Optional[str], direccion: Optional[str], place_id: Optional[str]) -> bool:
    actual = simplificar_texto(nombre_mostrar)
    if not actual:
        return True
    if "direccion por confirmar" in actual or "direccion no disponible" in actual:
        return True

    candidatos = {
        simplificar_texto(nombre_mostrar_desde_lugar(nombre, direccion, place_id)),
        simplificar_texto(normalizar_nombre(nombre, direccion, place_id)),
        simplificar_texto(referencia_desde_direccion(direccion, place_id)),
        simplificar_texto(ciudad_desde_direccion(direccion)),
    }
    return actual in candidatos


def normalizar_nombre(nombre: Optional[str], direccion: Optional[str], place_id: Optional[str]) -> str:
    nombre_limpio = capitalizar_frase(reparar_texto(nombre).replace("_", " ").replace("-", " "))
    if nombre_limpio.lower().startswith("drogueria "):
        resto = nombre_limpio[10:].strip()
        nombre_limpio = f"Drogueria {resto}".strip() if resto else "Drogueria"

    if es_nombre_generico(nombre_limpio):
        candidato = nombre_desde_place_id(place_id)
        if es_nombre_generico(candidato):
            referencia = referencia_desde_direccion(direccion, place_id)
            return f"Drogueria {referencia}".strip()
        return candidato

    return nombre_limpio


def normalizar_direccion(direccion: Optional[str]) -> str:
    texto = reparar_texto(direccion)
    if not texto:
        return "Direccion por confirmar"
    if simplificar_texto(texto) in {"direccion por confirmar", "direccion no disponible"}:
        return "Direccion por confirmar"
    return texto


def normalizar_lugar(lugar: dict) -> dict:
    lugar_normalizado = dict(lugar)
    lugar_normalizado["direccion"] = normalizar_direccion(lugar.get("direccion"))
    lugar_normalizado["nombre"] = normalizar_nombre(
        lugar.get("nombre"),
        lugar_normalizado["direccion"],
        lugar.get("place_id"),
    )
    lugar_normalizado["nombre_mostrar"] = nombre_mostrar_desde_lugar(
        lugar_normalizado["nombre"],
        lugar_normalizado["direccion"],
        lugar.get("place_id"),
    )
    return lugar_normalizado


def es_lugar_identificable(lugar: dict) -> bool:
    nombre = normalizar_nombre(lugar.get("nombre"), lugar.get("direccion"), lugar.get("place_id"))
    direccion = normalizar_direccion(lugar.get("direccion"))
    nombre_mostrar = nombre_mostrar_desde_lugar(nombre, direccion, lugar.get("place_id"))

    if not es_nombre_generico(nombre):
        return True
    if simplificar_texto(direccion) not in {"direccion por confirmar", "direccion no disponible"}:
        return True

    visible_simple = simplificar_texto(nombre_mostrar)
    if visible_simple and not re.fullmatch(r"(bogota|medellin|marinilla|envigado|itagui|cali|rionegro|bello|sabaneta)\s+drogueria", visible_simple):
        return True

    return False


def normalizar_drogueria_modelo(drogueria: DrogueriaReferencia) -> bool:
    nombre = normalizar_nombre(drogueria.nombre, drogueria.direccion, drogueria.place_id)
    direccion = normalizar_direccion(drogueria.direccion)
    nombre_mostrar = nombre_mostrar_desde_lugar(nombre, direccion, drogueria.place_id)
    hubo_cambios = False

    if drogueria.nombre != nombre:
        drogueria.nombre = nombre
        hubo_cambios = True
    if drogueria.direccion != direccion:
        drogueria.direccion = direccion
        hubo_cambios = True
    if nombre_mostrar_es_automatico(drogueria.nombre_mostrar, drogueria.nombre, drogueria.direccion, drogueria.place_id) and drogueria.nombre_mostrar != nombre_mostrar:
        drogueria.nombre_mostrar = nombre_mostrar
        hubo_cambios = True

    return hubo_cambios


def obtener_drogueria_por_id(db: Session, drogueria_id: int):
    return db.query(DrogueriaReferencia).filter(DrogueriaReferencia.id == drogueria_id).first()


def obtener_drogueria_por_place_id(db: Session, place_id: str):
    return db.query(DrogueriaReferencia).filter(DrogueriaReferencia.place_id == place_id).first()


def listar_droguerias(db: Session, saltar: int = 0, limite: int = 100):
    droguerias = db.query(DrogueriaReferencia).offset(saltar).limit(limite).all()
    hubo_cambios = False
    for drogueria in droguerias:
        hubo_cambios = normalizar_drogueria_modelo(drogueria) or hubo_cambios
    if hubo_cambios:
        db.commit()
    return droguerias


def crear_drogueria(db: Session, datos: DrogueriaCrear):
    datos_normalizados = normalizar_lugar(datos.model_dump())
    drogueria = DrogueriaReferencia(
        place_id=datos_normalizados["place_id"],
        nombre=datos_normalizados["nombre"],
        nombre_mostrar=datos_normalizados.get("nombre_mostrar"),
        nombre_confirmado=datos_normalizados.get("nombre_confirmado"),
        direccion=datos_normalizados["direccion"],
        direccion_confirmada=datos_normalizados.get("direccion_confirmada"),
        estado_revision=datos_normalizados.get("estado_revision") or "pendiente",
        telefono=datos_normalizados.get("telefono"),
        latitud=str(datos_normalizados["latitud"]) if datos_normalizados.get("latitud") is not None else None,
        longitud=str(datos_normalizados["longitud"]) if datos_normalizados.get("longitud") is not None else None,
        ubicacion=construir_punto(datos_normalizados.get("longitud"), datos_normalizados.get("latitud")),
        fuente=datos_normalizados.get("fuente", "manual"),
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

    if cambios.get("nombre_confirmado") or cambios.get("direccion_confirmada"):
        drogueria.estado_revision = cambios.get("estado_revision") or "confirmada"
    elif cambios.get("estado_revision"):
        drogueria.estado_revision = cambios["estado_revision"]

    normalizar_drogueria_modelo(drogueria)

    latitud = float(drogueria.latitud) if drogueria.latitud else None
    longitud = float(drogueria.longitud) if drogueria.longitud else None
    drogueria.ubicacion = construir_punto(longitud, latitud)

    db.commit()
    db.refresh(drogueria)
    return drogueria


def obtener_o_crear_desde_lugar(db: Session, lugar: dict):
    lugar_normalizado = normalizar_lugar(lugar)
    drogueria = obtener_drogueria_por_place_id(db, lugar_normalizado["place_id"])
    if drogueria:
        hubo_cambios = False
        nueva_latitud = float(lugar_normalizado["latitud"]) if lugar_normalizado.get("latitud") is not None else None
        nueva_longitud = float(lugar_normalizado["longitud"]) if lugar_normalizado.get("longitud") is not None else None
        actual_latitud = float(drogueria.latitud) if drogueria.latitud else None
        actual_longitud = float(drogueria.longitud) if drogueria.longitud else None

        if lugar_normalizado.get("direccion") and simplificar_texto(drogueria.direccion) == "direccion por confirmar":
            drogueria.direccion = lugar_normalizado["direccion"]
            hubo_cambios = True
        if es_nombre_generico(drogueria.nombre):
            drogueria.nombre = lugar_normalizado["nombre"]
            hubo_cambios = True
        if (
            nombre_mostrar_es_automatico(drogueria.nombre_mostrar, drogueria.nombre, drogueria.direccion, drogueria.place_id)
            and lugar_normalizado.get("nombre_mostrar")
        ):
            drogueria.nombre_mostrar = lugar_normalizado["nombre_mostrar"]
            hubo_cambios = True
        if not drogueria.telefono and lugar_normalizado.get("telefono"):
            drogueria.telefono = lugar_normalizado["telefono"]
            hubo_cambios = True
        if nueva_latitud is not None and nueva_longitud is not None:
            if (
                actual_latitud is None
                or actual_longitud is None
                or abs(actual_latitud - nueva_latitud) > 0.00001
                or abs(actual_longitud - nueva_longitud) > 0.00001
            ):
                drogueria.latitud = str(nueva_latitud)
                drogueria.longitud = str(nueva_longitud)
                drogueria.ubicacion = construir_punto(nueva_longitud, nueva_latitud)
                hubo_cambios = True
        if lugar_normalizado.get("fuente") and drogueria.fuente != lugar_normalizado.get("fuente"):
            drogueria.fuente = lugar_normalizado["fuente"]
            hubo_cambios = True
        if hubo_cambios or normalizar_drogueria_modelo(drogueria):
            db.commit()
            db.refresh(drogueria)
        return drogueria

    datos = DrogueriaCrear(
        place_id=lugar_normalizado["place_id"],
        nombre=lugar_normalizado["nombre"],
        direccion=lugar_normalizado["direccion"],
        telefono=lugar_normalizado.get("telefono"),
        latitud=float(lugar_normalizado["latitud"]) if lugar_normalizado.get("latitud") is not None else None,
        longitud=float(lugar_normalizado["longitud"]) if lugar_normalizado.get("longitud") is not None else None,
        fuente=lugar_normalizado.get("fuente", "openstreetmap"),
    )
    return crear_drogueria(db, datos)


def firma_deduplicacion(drogueria: DrogueriaReferencia):
    nombre = simplificar_texto(normalizar_nombre(drogueria.nombre, drogueria.direccion, drogueria.place_id))
    direccion = simplificar_texto(normalizar_direccion(drogueria.direccion))
    latitud = None
    longitud = None

    try:
        latitud = round(float(drogueria.latitud), 4) if drogueria.latitud else None
        longitud = round(float(drogueria.longitud), 4) if drogueria.longitud else None
    except (TypeError, ValueError):
        latitud = None
        longitud = None

    if direccion and direccion != "direccion por confirmar":
        partes = [parte for parte in direccion.split() if parte]
        direccion_clave = " ".join(partes[:8])
        return ("direccion", nombre, direccion_clave)

    if latitud is not None and longitud is not None:
        return ("coordenadas", nombre, latitud, longitud)

    return ("basica", nombre, simplificar_texto(drogueria.place_id))


def puntaje_drogueria(drogueria: DrogueriaReferencia, inventarios_por_drogueria: dict[int, list[Inventario]]) -> int:
    puntaje = 0
    puntaje += 5 if not es_nombre_generico(drogueria.nombre) else 0
    puntaje += 3 if simplificar_texto(drogueria.direccion) != "direccion por confirmar" else 0
    puntaje += 1 if drogueria.telefono else 0
    puntaje += len(inventarios_por_drogueria.get(drogueria.id, [])) * 4
    puntaje -= drogueria.id
    return puntaje


def depurar_droguerias_duplicadas(db: Session):
    droguerias = db.query(DrogueriaReferencia).all()
    inventarios = db.query(Inventario).all()
    inventarios_por_drogueria: dict[int, list[Inventario]] = {}
    for inventario in inventarios:
        inventarios_por_drogueria.setdefault(inventario.drogueria_id, []).append(inventario)

    grupos: dict[tuple, list[DrogueriaReferencia]] = {}
    for drogueria in droguerias:
        normalizar_drogueria_modelo(drogueria)
        firma = firma_deduplicacion(drogueria)
        grupos.setdefault(firma, []).append(drogueria)

    fusionadas = []
    total_droguerias_eliminadas = 0
    total_inventarios_reasignados = 0
    total_inventarios_fusionados = 0

    for grupo in grupos.values():
        if len(grupo) < 2:
            continue

        ordenadas = sorted(
            grupo,
            key=lambda drogueria: puntaje_drogueria(drogueria, inventarios_por_drogueria),
            reverse=True,
        )
        principal = ordenadas[0]
        duplicadas = ordenadas[1:]

        for duplicada in duplicadas:
            for inventario in list(inventarios_por_drogueria.get(duplicada.id, [])):
                inventario_principal = next(
                    (
                        item
                        for item in inventarios_por_drogueria.get(principal.id, [])
                        if item.medicamento_id == inventario.medicamento_id
                    ),
                    None,
                )

                if inventario_principal:
                    inventario_principal.cantidad_stock += inventario.cantidad_stock
                    inventario_principal.esta_disponible = (
                        inventario_principal.esta_disponible or inventario.esta_disponible or inventario_principal.cantidad_stock > 0
                    )
                    inventario_principal.precio = inventario_principal.precio or inventario.precio
                    inventario_principal.lote = inventario_principal.lote or inventario.lote
                    inventario_principal.fecha_vencimiento = inventario_principal.fecha_vencimiento or inventario.fecha_vencimiento
                    db.query(MovimientoInventario).filter(
                        MovimientoInventario.inventario_id == inventario.id
                    ).update({"inventario_id": inventario_principal.id})
                    db.delete(inventario)
                    total_inventarios_fusionados += 1
                else:
                    inventario.drogueria_id = principal.id
                    inventarios_por_drogueria.setdefault(principal.id, []).append(inventario)
                    total_inventarios_reasignados += 1

            db.delete(duplicada)
            total_droguerias_eliminadas += 1
            fusionadas.append(
                {
                    "principal_id": principal.id,
                    "principal": principal.nombre,
                    "eliminada_id": duplicada.id,
                    "eliminada": duplicada.nombre,
                }
            )

    db.commit()
    return {
        "grupos_detectados": len([grupo for grupo in grupos.values() if len(grupo) > 1]),
        "droguerias_eliminadas": total_droguerias_eliminadas,
        "inventarios_reasignados": total_inventarios_reasignados,
        "inventarios_fusionados": total_inventarios_fusionados,
        "fusionadas": fusionadas[:20],
    }


def recalcular_nombres_visibles(db: Session, forzar: bool = False):
    droguerias = db.query(DrogueriaReferencia).all()
    actualizadas = 0

    for drogueria in droguerias:
        nombre = normalizar_nombre(drogueria.nombre, drogueria.direccion, drogueria.place_id)
        direccion = normalizar_direccion(drogueria.direccion)
        nombre_mostrar = nombre_mostrar_desde_lugar(nombre, direccion, drogueria.place_id)

        if drogueria.nombre != nombre:
            drogueria.nombre = nombre

        if drogueria.direccion != direccion:
            drogueria.direccion = direccion

        if forzar or nombre_mostrar_es_automatico(drogueria.nombre_mostrar, drogueria.nombre, drogueria.direccion, drogueria.place_id):
            if drogueria.nombre_mostrar != nombre_mostrar:
                drogueria.nombre_mostrar = nombre_mostrar
                actualizadas += 1

    db.commit()
    return {"droguerias_revisadas": len(droguerias), "nombres_actualizados": actualizadas}
