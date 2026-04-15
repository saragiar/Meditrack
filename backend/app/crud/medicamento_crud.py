from sqlalchemy.orm import Session
from sqlalchemy import or_
import unicodedata
from app.models.medicamento import Medicamento
from app.schemas.medicamento_esquema import MedicamentoCrear

def quitar_tildes(texto: str) -> str:
    """Elimina tildes y convierte a ASCII"""
    if not texto:
        return ""
    return unicodedata.normalize('NFKD', texto).encode('ASCII', 'ignore').decode('utf-8')

def obtener_medicamentos(db: Session, saltar: int = 0, limite: int = 100):
    return db.query(Medicamento).offset(saltar).limit(limite).all()

def obtener_medicamento_por_id(db: Session, medicamento_id: int):
    return db.query(Medicamento).filter(Medicamento.id == medicamento_id).first()

def buscar_medicamentos(db: Session, consulta: str):
    """Busca medicamentos ignorando tildes y mayúsculas"""
    consulta_limpia = quitar_tildes(consulta.lower())
    
    # Obtener todos los medicamentos (para MVP con pocos datos)
    todos = db.query(Medicamento).all()
    
    resultados = []
    for m in todos:
        nombre_limpio = quitar_tildes(m.nombre_comercial.lower()) if m.nombre_comercial else ""
        generico_limpio = quitar_tildes(m.nombre_generico.lower()) if m.nombre_generico else ""
        principio_limpio = quitar_tildes(m.principio_activo.lower()) if m.principio_activo else ""
        
        if (consulta_limpia in nombre_limpio or 
            consulta_limpia in generico_limpio or 
            consulta_limpia in principio_limpio):
            resultados.append(m)
    
    return resultados

def crear_medicamento(db: Session, medicamento: MedicamentoCrear):
    db_medicamento = Medicamento(**medicamento.model_dump())
    db.add(db_medicamento)
    db.commit()
    db.refresh(db_medicamento)
    return db_medicamento

def actualizar_medicamento(db: Session, medicamento_id: int, medicamento_data: MedicamentoCrear):
    db_medicamento = obtener_medicamento_por_id(db, medicamento_id)
    if not db_medicamento:
        return None
    
    for key, value in medicamento_data.model_dump().items():
        setattr(db_medicamento, key, value)
    
    db.commit()
    db.refresh(db_medicamento)
    return db_medicamento

def eliminar_medicamento(db: Session, medicamento_id: int):
    db_medicamento = obtener_medicamento_por_id(db, medicamento_id)
    if not db_medicamento:
        return False
    
    db.delete(db_medicamento)
    db.commit()
    return True

def obtener_sugerencias_busqueda(db: Session, termino: str, limite: int = 10):
    medicamentos = buscar_medicamentos(db, termino)
    sugerencias = []
    for m in medicamentos[:limite]:
        if m.nombre_comercial:
            sugerencias.append(m.nombre_comercial)
        if m.nombre_generico:
            sugerencias.append(m.nombre_generico)
    return list(set(sugerencias))[:limite]