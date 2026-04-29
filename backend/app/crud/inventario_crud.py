from math import asin, cos, radians, sin, sqrt

from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models.inventario import Inventario
from app.models.movimiento_inventario import MovimientoInventario, TipoMovimiento
from app.models.drogueria_referencia import DrogueriaReferencia
from app.models.medicamento import Medicamento
from app.services.ciudades import obtener_ciudad


MEDICAMENTOS_DEMO = [
    {
        "nombre_comercial": "Acetaminofen 500mg",
        "nombre_generico": "Acetaminofen",
        "principio_activo": "Acetaminofen",
        "concentracion": "500 mg",
        "forma_farmaceutica": "Tableta",
        "laboratorio": "MK",
    },
    {
        "nombre_comercial": "Ibuprofeno 400mg",
        "nombre_generico": "Ibuprofeno",
        "principio_activo": "Ibuprofeno",
        "concentracion": "400 mg",
        "forma_farmaceutica": "Tableta",
        "laboratorio": "Genfar",
    },
    {
        "nombre_comercial": "Loratadina 10mg",
        "nombre_generico": "Loratadina",
        "principio_activo": "Loratadina",
        "concentracion": "10 mg",
        "forma_farmaceutica": "Tableta",
        "laboratorio": "MK",
    },
    {
        "nombre_comercial": "Omeprazol 20mg",
        "nombre_generico": "Omeprazol",
        "principio_activo": "Omeprazol",
        "concentracion": "20 mg",
        "forma_farmaceutica": "Capsula",
        "laboratorio": "Genfar",
    },
    {
        "nombre_comercial": "Naproxeno 250mg",
        "nombre_generico": "Naproxeno",
        "principio_activo": "Naproxeno",
        "concentracion": "250 mg",
        "forma_farmaceutica": "Tableta",
        "laboratorio": "MK",
    },
]


def _distancia_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radio = 6371
    lat1_rad = radians(lat1)
    lat2_rad = radians(lat2)
    delta_lat = radians(lat2 - lat1)
    delta_lon = radians(lon2 - lon1)
    a = sin(delta_lat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon / 2) ** 2
    c = 2 * asin(sqrt(a))
    return radio * c


def _asegurar_medicamentos_demo(db: Session):
    existentes = db.query(Medicamento).all()
    existentes_por_generico = {med.nombre_generico.lower(): med for med in existentes if med.nombre_generico}
    medicamentos_demo = []
    hubo_cambios = False

    for medicamento_demo in MEDICAMENTOS_DEMO:
        clave = medicamento_demo["nombre_generico"].lower()
        if clave in existentes_por_generico:
            medicamentos_demo.append(existentes_por_generico[clave])
            continue

        nuevo = Medicamento(**medicamento_demo)
        db.add(nuevo)
        db.flush()
        existentes_por_generico[clave] = nuevo
        medicamentos_demo.append(nuevo)
        hubo_cambios = True

    if hubo_cambios:
        db.commit()

    return medicamentos_demo

def obtener_inventario(db: Session, drogueria_id: int = None, medicamento_id: int = None):
    query = db.query(Inventario)
    if drogueria_id:
        query = query.filter(Inventario.drogueria_id == drogueria_id)
    if medicamento_id:
        query = query.filter(Inventario.medicamento_id == medicamento_id)
    return query.all()

def obtener_inventario_por_id(db: Session, inventario_id: int):
    return db.query(Inventario).filter(Inventario.id == inventario_id).first()

def obtener_inventario_por_drogueria_medicamento(db: Session, drogueria_id: int, medicamento_id: int):
    return db.query(Inventario).filter(
        and_(
            Inventario.drogueria_id == drogueria_id,
            Inventario.medicamento_id == medicamento_id
        )
    ).first()

def obtener_o_crear_inventario(db: Session, drogueria_id: int, medicamento_id: int):
    inventario = obtener_inventario_por_drogueria_medicamento(db, drogueria_id, medicamento_id)
    
    if not inventario:
        inventario = Inventario(
            drogueria_id=drogueria_id,
            medicamento_id=medicamento_id,
            cantidad_stock=0,
            esta_disponible=False
        )
        db.add(inventario)
        db.commit()
        db.refresh(inventario)
    
    return inventario

def actualizar_stock(
    db: Session, 
    inventario_id: int, 
    nueva_cantidad: int, 
    precio: float = None, 
    lote: str = None,
    fecha_vencimiento = None,
    razon: str = "Actualización manual",
    usuario_id: int = None
):
    inventario = obtener_inventario_por_id(db, inventario_id)
    if not inventario:
        return None
    
    cantidad_anterior = inventario.cantidad_stock
    inventario.cantidad_stock = nueva_cantidad
    inventario.esta_disponible = nueva_cantidad > 0
    
    if precio is not None:
        inventario.precio = precio
    if lote is not None:
        inventario.lote = lote
    if fecha_vencimiento is not None:
        inventario.fecha_vencimiento = fecha_vencimiento
    
    if nueva_cantidad > cantidad_anterior:
        tipo = TipoMovimiento.ENTRADA
    elif nueva_cantidad < cantidad_anterior:
        tipo = TipoMovimiento.SALIDA
    else:
        tipo = TipoMovimiento.AJUSTE
    
    cantidad_diferencia = abs(nueva_cantidad - cantidad_anterior)
    
    if cantidad_diferencia > 0:
        movimiento = MovimientoInventario(
            inventario_id=inventario.id,
            tipo_movimiento=tipo,
            cantidad=cantidad_diferencia,
            precio_en_momento=precio or inventario.precio,
            razon=razon,
            usuario_id=usuario_id
        )
        db.add(movimiento)
    
    db.commit()
    db.refresh(inventario)
    return inventario

def obtener_inventario_disponible(db: Session, medicamento_ids: list):
    return db.query(Inventario).filter(
        Inventario.medicamento_id.in_(medicamento_ids),
        Inventario.esta_disponible == True,
        Inventario.cantidad_stock > 0
    ).all()


def sembrar_inventario_demo_ciudad(db: Session, ciudad_slug: str, usuario_id: int = None):
    ciudad = obtener_ciudad(ciudad_slug)
    if not ciudad:
        return {"creados": 0, "actualizados": 0, "medicamentos": 0, "droguerias": 0}

    medicamentos = _asegurar_medicamentos_demo(db)
    medicamentos_base = medicamentos[:5]
    droguerias = db.query(DrogueriaReferencia).all()
    droguerias_ciudad = []

    for drogueria in droguerias:
        try:
            latitud = float(drogueria.latitud) if drogueria.latitud is not None else None
            longitud = float(drogueria.longitud) if drogueria.longitud is not None else None
        except (TypeError, ValueError):
            latitud = None
            longitud = None

        if latitud is None or longitud is None:
            continue

        distancia = _distancia_km(float(ciudad["latitud"]), float(ciudad["longitud"]), latitud, longitud)
        if distancia <= float(ciudad.get("radio_busqueda_km") or 10) + 6:
            droguerias_ciudad.append((drogueria, distancia))

    droguerias_ciudad.sort(key=lambda item: item[1])
    droguerias_seleccionadas = [drogueria for drogueria, _ in droguerias_ciudad]

    if not droguerias_seleccionadas or not medicamentos_base:
        return {"creados": 0, "actualizados": 0, "medicamentos": len(medicamentos_base), "droguerias": len(droguerias_seleccionadas)}

    creados = 0
    actualizados = 0

    for indice_drogueria, drogueria in enumerate(droguerias_seleccionadas):
        for indice_medicamento, medicamento in enumerate(medicamentos_base):
            inventario_existente = obtener_inventario_por_drogueria_medicamento(db, drogueria.id, medicamento.id)
            inventario = inventario_existente or obtener_o_crear_inventario(db, drogueria.id, medicamento.id)
            cantidad = 18 + (indice_drogueria * 6) + (indice_medicamento * 4)
            precio = 6500 + (indice_medicamento * 1800) + (indice_drogueria * 350)
            lote = f"DEMO-{ciudad_slug.upper()}-{indice_drogueria + 1}{indice_medicamento + 1}"
            debe_sembrarse = (
                inventario_existente is None
                or inventario.cantidad_stock is None
                or inventario.cantidad_stock <= 0
                or inventario.precio is None
                or not inventario.lote
            )

            if debe_sembrarse:
                actualizar_stock(
                    db,
                    inventario.id,
                    cantidad,
                    precio,
                    lote,
                    None,
                    f"Sembrado demo {ciudad['nombre']}",
                    usuario_id,
                )
                if inventario_existente:
                    actualizados += 1
                else:
                    creados += 1

    return {
        "creados": creados,
        "actualizados": actualizados,
        "medicamentos": len(medicamentos_base),
        "droguerias": len(droguerias_seleccionadas),
    }
