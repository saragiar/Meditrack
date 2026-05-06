from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from geoalchemy2 import Geometry
from app.db.conexion import Base

class DrogueriaReferencia(Base):
    __tablename__ = "droguerias_referencia"
    
    id = Column(Integer, primary_key=True, index=True)
    place_id = Column(String(255), unique=True, nullable=False, index=True)
    nombre = Column(String(150), nullable=False)
    nombre_mostrar = Column(String(255), nullable=True)
    nombre_confirmado = Column(String(255), nullable=True)
    direccion = Column(String(255), nullable=False)
    direccion_confirmada = Column(String(255), nullable=True)
    estado_revision = Column(String(20), nullable=False, default="pendiente")
    telefono = Column(String(20), nullable=True)
    latitud = Column(String(20), nullable=True)
    longitud = Column(String(20), nullable=True)
    ubicacion = Column(Geometry("POINT", srid=4326), nullable=True)
    fuente = Column(String(20), default="openstreetmap")
    fecha_creacion = Column(DateTime(timezone=True), server_default=func.now())
