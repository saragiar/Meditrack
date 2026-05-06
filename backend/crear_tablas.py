from sqlalchemy import text

from app.db.conexion import Base, motor
from app.models.drogueria_referencia import DrogueriaReferencia
from app.models.inventario import Inventario
from app.models.medicamento import Medicamento
from app.models.movimiento_inventario import MovimientoInventario
from app.models.usuario import Usuario

print("Creando tablas en la base de datos...")

try:
    with motor.connect() as conexion:
        conexion.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        conexion.commit()

    Base.metadata.create_all(bind=motor)

    with motor.connect() as conexion:
        conexion.execute(text(
            "ALTER TABLE droguerias_referencia "
            "ADD COLUMN IF NOT EXISTS nombre_mostrar VARCHAR(255)"
        ))
        conexion.execute(text(
            "ALTER TABLE droguerias_referencia "
            "ADD COLUMN IF NOT EXISTS nombre_confirmado VARCHAR(255)"
        ))
        conexion.execute(text(
            "ALTER TABLE droguerias_referencia "
            "ADD COLUMN IF NOT EXISTS ubicacion geometry(Point, 4326)"
        ))
        conexion.execute(text(
            "ALTER TABLE droguerias_referencia "
            "ADD COLUMN IF NOT EXISTS direccion_confirmada VARCHAR(255)"
        ))
        conexion.execute(text(
            "ALTER TABLE droguerias_referencia "
            "ADD COLUMN IF NOT EXISTS estado_revision VARCHAR(20) DEFAULT 'pendiente'"
        ))
        conexion.execute(text(
            "CREATE INDEX IF NOT EXISTS idx_droguerias_referencia_ubicacion "
            "ON droguerias_referencia USING GIST (ubicacion)"
        ))
        conexion.commit()

    print("\nTablas creadas exitosamente.")
    print("\nTablas creadas:")
    print("  - usuarios")
    print("  - medicamentos")
    print("  - droguerias_referencia")
    print("  - inventario")
    print("  - movimientos_inventario")
except Exception as e:
    print(f"\nError al crear tablas: {e}")
