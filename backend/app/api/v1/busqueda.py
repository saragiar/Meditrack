from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.conexion import obtener_db
from app.models.medicamento import Medicamento
from app.models.inventario import Inventario
from app.models.drogueria_referencia import DrogueriaReferencia
from app.schemas.busqueda_esquema import SolicitudBusqueda, RespuestaBusqueda, ResultadoDrogueria
from app.crud.medicamento_crud import buscar_medicamentos as buscar_en_bd  

router = APIRouter()

@router.post("/medicamentos", response_model=RespuestaBusqueda)
async def buscar_medicamentos(solicitud: SolicitudBusqueda, db: Session = Depends(obtener_db)):
    """
    Busca medicamentos en el inventario registrado
    """
    
    # 1. Buscar medicamentos que coincidan con la consulta
    medicamentos = buscar_en_bd(db, solicitud.consulta)  # ← SIN AWAIT
    
    if not medicamentos:
        return RespuestaBusqueda(
            consulta=solicitud.consulta,
            resultados=[],
            total=0,
            mensaje="No se encontraron medicamentos con ese nombre"
        )

    
    # 2. Obtener IDs de los medicamentos encontrados
    ids_medicamentos = [m.id for m in medicamentos]
    
    # 3. Buscar inventario disponible para esos medicamentos
    inventarios = db.query(Inventario).filter(
        Inventario.medicamento_id.in_(ids_medicamentos),
        Inventario.esta_disponible == True,
        Inventario.cantidad_stock > 0
    ).all()
    
    if not inventarios:
        return RespuestaBusqueda(
            consulta=solicitud.consulta,
            resultados=[],
            total=0,
            mensaje="No hay disponibilidad en droguerías registradas"
        )
    
    # 4. Construir resultados
    resultados = []
    
    for inv in inventarios:
        # Obtener droguería
        drogueria = db.query(DrogueriaReferencia).filter(
            DrogueriaReferencia.id == inv.drogueria_id
        ).first()
        
        # Obtener medicamento
        medicamento = next((m for m in medicamentos if m.id == inv.medicamento_id), None)
        
        if drogueria and medicamento:
            resultados.append(ResultadoDrogueria(
                id=drogueria.id,
                place_id=drogueria.place_id,
                nombre=drogueria.nombre,
                direccion=drogueria.direccion,
                latitud=drogueria.latitud,
                longitud=drogueria.longitud,
                distancia_km=None,  # Sin geolocalización por ahora
                precio=inv.precio,
                disponible=inv.esta_disponible,
                stock=inv.cantidad_stock,
                lote=inv.lote,
                fecha_vencimiento=str(inv.fecha_vencimiento) if inv.fecha_vencimiento else None,
                medicamento_id=medicamento.id,
                medicamento_nombre=medicamento.nombre_comercial,
                medicamento_generico=medicamento.nombre_generico,
                laboratorio=medicamento.laboratorio,
                requiere_receta=medicamento.requiere_receta,
                fuente=drogueria.fuente
            ))
    
    # 5. Ordenar resultados
    if solicitud.ordenar_por == "precio":
        resultados.sort(key=lambda x: x.precio if x.precio else float('inf'))
    elif solicitud.ordenar_por == "balanceado":
        # Para MVP, ordenar por precio como fallback
        resultados.sort(key=lambda x: x.precio if x.precio else float('inf'))
    else:
        # Por defecto, ordenar por nombre de droguería
        resultados.sort(key=lambda x: x.nombre)
    
    # 6. Limitar resultados
    resultados = resultados[:10]
    
    return RespuestaBusqueda(
        consulta=solicitud.consulta,
        ubicacion_procesada=solicitud.ubicacion_texto if solicitud.ubicacion_texto else None,
        resultados=resultados,
        total=len(resultados),
        mensaje=f"Se encontraron {len(resultados)} droguerías con disponibilidad" if resultados else "No se encontró disponibilidad"
    )