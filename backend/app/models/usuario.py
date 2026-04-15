from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum
from sqlalchemy.sql import func
from app.db.conexion import Base
import enum

class RolUsuario(str, enum.Enum):
    PACIENTE = "paciente"
    ADMIN = "admin"
    FARMACIA = "farmacia"

class Usuario(Base):
    __tablename__ = "usuarios"
    
    id = Column(Integer, primary_key=True, index=True)
    correo_electronico = Column(String(100), unique=True, index=True, nullable=False)
    nombre_completo = Column(String(100), nullable=False)
    contraseña_encriptada = Column(String(255), nullable=False)
    rol = Column(Enum(RolUsuario), default=RolUsuario.PACIENTE)
    esta_activo = Column(Boolean, default=True)
    fecha_creacion = Column(DateTime(timezone=True), server_default=func.now())