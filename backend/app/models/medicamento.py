from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.sql import func
from app.db.conexion import Base

class Medicamento(Base):
    __tablename__ = "medicamentos"
    
    id = Column(Integer, primary_key=True, index=True)
    nombre_comercial = Column(String(150), nullable=False, index=True)
    nombre_generico = Column(String(150), nullable=False, index=True)
    principio_activo = Column(String(200), nullable=True)
    concentracion = Column(String(50), nullable=True)
    forma_farmaceutica = Column(String(50), nullable=True)
    laboratorio = Column(String(100), nullable=True)
    presentacion = Column(String(100), nullable=True)
    registro_sanitario = Column(String(50), unique=True, nullable=True)
    categoria = Column(String(50), nullable=True)
    requiere_receta = Column(Boolean, default=False)
    descripcion = Column(Text, nullable=True)
    fecha_creacion = Column(DateTime(timezone=True), server_default=func.now())
    fecha_actualizacion = Column(DateTime(timezone=True), onupdate=func.now())