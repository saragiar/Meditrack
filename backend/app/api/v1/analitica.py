from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

from app.api.dependencias.autenticacion import verificar_admin
from app.db.conexion import obtener_db
from app.models.inventario import Inventario
from app.models.medicamento import Medicamento

router = APIRouter()


@router.get("/inventario")
def resumen_inventario(db: Session = Depends(obtener_db), admin=Depends(verificar_admin)):
    inventarios = db.query(Inventario).all()
    if not inventarios:
        return {
            "total_items": 0,
            "items_disponibles": 0,
            "valor_estimado_inventario": 0,
            "alertas_stock_bajo": [],
        }

    datos = pd.DataFrame([{
        "id": inv.id,
        "medicamento_id": inv.medicamento_id,
        "drogueria_id": inv.drogueria_id,
        "stock": inv.cantidad_stock,
        "precio": inv.precio or 0,
        "disponible": inv.esta_disponible,
        "stock_minimo": inv.alerta_stock_minimo,
    } for inv in inventarios])

    datos["valor"] = datos["stock"] * datos["precio"]
    stock_bajo = datos[datos["stock"] <= datos["stock_minimo"]].sort_values("stock").head(10)

    if len(datos) > 1:
        scaler = MinMaxScaler()
        deficit = (datos["stock_minimo"] - datos["stock"]).clip(lower=0).to_frame("deficit")
        datos[["prioridad_reabastecimiento"]] = scaler.fit_transform(deficit)
    else:
        datos["prioridad_reabastecimiento"] = 1.0 if datos.iloc[0]["stock"] <= datos.iloc[0]["stock_minimo"] else 0.0

    alertas = []
    for fila in stock_bajo.to_dict(orient="records"):
        medicamento = db.query(Medicamento).filter(Medicamento.id == fila["medicamento_id"]).first()
        alertas.append({
            "inventario_id": fila["id"],
            "medicamento_id": fila["medicamento_id"],
            "medicamento": medicamento.nombre_comercial if medicamento else None,
            "drogueria_id": fila["drogueria_id"],
            "stock": int(fila["stock"]),
            "stock_minimo": int(fila["stock_minimo"]),
        })

    return {
        "total_items": int(len(datos)),
        "items_disponibles": int(datos["disponible"].sum()),
        "valor_estimado_inventario": float(datos["valor"].sum()),
        "precio_promedio": float(datos[datos["precio"] > 0]["precio"].mean()) if len(datos[datos["precio"] > 0]) else 0,
        "alertas_stock_bajo": alertas,
    }
