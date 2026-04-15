from sqlalchemy import Column, Integer, Float, Boolean, DateTime, ForeignKey,String
from sqlalchemy.sql import func
from app.db.conexion import Base

class Inventario(Base):
    __tablename__ = "inventario"
    
    id = Column(Integer, primary_key=True, index=True)
    drogueria_id = Column(Integer, ForeignKey("droguerias_referencia.id"), nullable=False)
    medicamento_id = Column(Integer, ForeignKey("medicamentos.id"), nullable=False)
    lote = Column(String(50), nullable=True)
    fecha_vencimiento = Column(DateTime, nullable=True)
    cantidad_stock = Column(Integer, default=0)
    alerta_stock_minimo = Column(Integer, default=5)
    precio = Column(Float, nullable=True)
    esta_disponible = Column(Boolean, default=False)
    ultima_actualizacion = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    actualizado_por = Column(Integer, ForeignKey("usuarios.id"), nullable=True)