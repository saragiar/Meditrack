from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.conexion import obtener_db
from app.schemas.usuario_esquema import UsuarioRegistro, UsuarioLogin, UsuarioRespuesta, TokenRespuesta
from app.crud.usuario_crud import obtener_usuario_por_correo, crear_usuario
from app.utils.seguridad import verificar_contraseña, crear_token_acceso

router = APIRouter()

@router.post("/registro", response_model=UsuarioRespuesta, status_code=status.HTTP_201_CREATED)
def registrar_usuario(datos_usuario: UsuarioRegistro, db: Session = Depends(obtener_db)):
    usuario_existente = obtener_usuario_por_correo(db, datos_usuario.correo_electronico)
    if usuario_existente:
        raise HTTPException(status_code=400, detail="El correo ya está registrado")
    
    nuevo_usuario = crear_usuario(
        db, 
        datos_usuario.correo_electronico, 
        datos_usuario.nombre_completo, 
        datos_usuario.contraseña,
        datos_usuario.rol
    )
    return nuevo_usuario

@router.post("/login", response_model=TokenRespuesta)
def iniciar_sesion(datos_usuario: UsuarioLogin, db: Session = Depends(obtener_db)):
    usuario = obtener_usuario_por_correo(db, datos_usuario.correo_electronico)
    if not usuario or not usuario.esta_activo:
        raise HTTPException(status_code=400, detail="Credenciales incorrectas")
    
    if not verificar_contraseña(datos_usuario.contraseña, usuario.contraseña_encriptada):
        raise HTTPException(status_code=400, detail="Credenciales incorrectas")
    
    token_acceso = crear_token_acceso({
        "sub": usuario.correo_electronico,
        "usuario_id": usuario.id,
        "rol": usuario.rol.value if hasattr(usuario.rol, 'value') else usuario.rol
    })
    
    return {
        "access_token": token_acceso,
        "usuario": usuario
    }