from sqlalchemy.orm import Session
from app.models.usuario import Usuario, RolUsuario
from app.utils.seguridad import obtener_hash_contraseña

def obtener_usuario_por_correo(db: Session, correo: str):
    return db.query(Usuario).filter(Usuario.correo_electronico == correo).first()

def obtener_usuario_por_id(db: Session, usuario_id: int):
    return db.query(Usuario).filter(Usuario.id == usuario_id).first()

def crear_usuario(db: Session, correo: str, nombre: str, contraseña: str, rol: str = "paciente"):
    contraseña_encriptada = obtener_hash_contraseña(contraseña)
    usuario = Usuario(
        correo_electronico=correo,
        nombre_completo=nombre,
        contraseña_encriptada=contraseña_encriptada,
        rol=RolUsuario(rol) if rol in ["paciente", "admin", "farmacia"] else RolUsuario.PACIENTE
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario