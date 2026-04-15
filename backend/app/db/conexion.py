from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import configuracion

motor = create_engine(
    configuracion.DATABASE_URL,
    pool_pre_ping=True,
    echo=configuracion.DEBUG
)

SesionLocal = sessionmaker(autocommit=False, autoflush=False, bind=motor)

Base = declarative_base()

def obtener_db():
    db = SesionLocal()
    try:
        yield db
    finally:
        db.close()