from app.db.conexion import motor, Base
from app.models.usuario import Usuario
from app.models.medicamento import Medicamento
from app.models.drogueria_referencia import DrogueriaReferencia
from app.models.inventario import Inventario
from app.models.movimiento_inventario import MovimientoInventario

print("Creando tablas en la base de datos...")

try:
    Base.metadata.create_all(bind=motor)
    print("\n✅ ¡Tablas creadas exitosamente!")
    print("\nTablas creadas:")
    print("  - usuarios")
    print("  - medicamentos")
    print("  - droguerias_referencia")
    print("  - inventario")
    print("  - movimientos_inventario")
except Exception as e:
    print(f"\n❌ Error al crear tablas: {e}")