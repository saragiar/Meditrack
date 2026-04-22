import unicodedata

from sqlalchemy.orm import Session

from app.models.medicamento import Medicamento
from app.schemas.medicamento_esquema import MedicamentoCrear


def quitar_tildes(texto: str) -> str:
    if not texto:
        return ""
    return unicodedata.normalize("NFKD", texto).encode("ASCII", "ignore").decode("utf-8")


def obtener_medicamentos(db: Session, saltar: int = 0, limite: int = 100):
    return db.query(Medicamento).offset(saltar).limit(limite).all()


def obtener_medicamento_por_id(db: Session, medicamento_id: int):
    return db.query(Medicamento).filter(Medicamento.id == medicamento_id).first()


def buscar_medicamentos(db: Session, consulta: str):
    """Busca ignorando tildes, mayusculas, minusculas y orden de palabras."""
    consulta_limpia = quitar_tildes(consulta.lower())
    tokens = [token for token in consulta_limpia.replace("-", " ").split() if len(token) > 1]
    todos = db.query(Medicamento).all()

    resultados_con_puntaje = []
    for medicamento in todos:
        campos = [
            medicamento.nombre_comercial,
            medicamento.nombre_generico,
            medicamento.principio_activo,
            medicamento.concentracion,
            medicamento.forma_farmaceutica,
            medicamento.laboratorio,
            medicamento.presentacion,
            medicamento.categoria,
        ]
        texto = quitar_tildes(" ".join([campo.lower() for campo in campos if campo]))

        if consulta_limpia in texto:
            resultados_con_puntaje.append((medicamento, len(tokens) + 2))
            continue

        puntaje = sum(1 for token in tokens if token in texto)
        if puntaje > 0:
            resultados_con_puntaje.append((medicamento, puntaje))

    resultados_con_puntaje.sort(key=lambda item: item[1], reverse=True)
    return [medicamento for medicamento, _ in resultados_con_puntaje]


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
    for medicamento in medicamentos[:limite]:
        if medicamento.nombre_comercial:
            sugerencias.append(medicamento.nombre_comercial)
        if medicamento.nombre_generico:
            sugerencias.append(medicamento.nombre_generico)
    return list(set(sugerencias))[:limite]
