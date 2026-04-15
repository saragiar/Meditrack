from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models.inventario import Inventario
from app.models.movimiento_inventario import MovimientoInventario, TipoMovimiento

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