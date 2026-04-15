from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.conexion import obtener_db
from app.models.medicamento import Medicamento
from app.models.inventario import Inventario
from app.models.drogueria_referencia import DrogueriaReferencia
from app.schemas.busqueda_esquema import SolicitudBusqueda, ResultadoDrogueria, RecomendacionResponse
from app.services.buscador_droguerias import buscador_droguerias
from app.crud.medicamento_crud import buscar_medicamentos

router = APIRouter()

@router.post("/mejor-opcion", response_model=RecomendacionResponse)
async def recomendar_mejor_opcion(
    solicitud: SolicitudBusqueda,
    criterio: str = "balanceado",
    db: Session = Depends(obtener_db)
):
    """Recomienda la mejor opción según: 'cercana', 'barata', o 'balanceado'"""
    
    latitud_usuario = solicitud.latitud
    longitud_usuario = solicitud.longitud
    
    if solicitud.ubicacion_texto and (not latitud_usuario or not longitud_usuario):
        coordenadas = await buscador_droguerias.geocodificar_ubicacion(solicitud.ubicacion_texto)
        if coordenadas:
            latitud_usuario = coordenadas["latitud"]
            longitud_usuario = coordenadas["longitud"]
    
    medicamentos = buscar_medicamentos(db, solicitud.consulta)
    
    if not medicamentos:
        return RecomendacionResponse(
            consulta=solicitud.consulta,
            criterio=criterio,
            mejor_opcion=None,
            razon="Medicamento no encontrado en el catálogo",
            alternativas=[]
        )
    
    ids_medicamentos = [m.id for m in medicamentos]
    
    farmacias_cercanas = []
    if latitud_usuario and longitud_usuario:
        farmacias_cercanas = await buscador_droguerias.buscar_farmacias_cercanas(
            latitud_usuario, longitud_usuario, radio_km=solicitud.distancia_maxima_km, limite=20
        )
    
    resultados = []
    
    for farmacia in farmacias_cercanas:
        drogueria_bd = db.query(DrogueriaReferencia).filter(
            DrogueriaReferencia.place_id == farmacia["place_id"]
        ).first()
        
        if not drogueria_bd:
            drogueria_bd = DrogueriaReferencia(
                place_id=farmacia["place_id"],
                nombre=farmacia["nombre"],
                direccion=farmacia["direccion"],
                latitud=farmacia["latitud"],
                longitud=farmacia["longitud"],
                fuente=farmacia["fuente"]
            )
            db.add(drogueria_bd)
            db.commit()
            db.refresh(drogueria_bd)
        
        inventario = db.query(Inventario).filter(
            Inventario.drogueria_id == drogueria_bd.id,
            Inventario.medicamento_id.in_(ids_medicamentos),
            Inventario.esta_disponible == True,
            Inventario.cantidad_stock > 0
        ).first()
        
        if inventario:
            medicamento = next((m for m in medicamentos if m.id == inventario.medicamento_id), None)
            if medicamento:
                resultados.append({
                    "drogueria": drogueria_bd,
                    "farmacia_data": farmacia,
                    "inventario": inventario,
                    "medicamento": medicamento,
                    "distancia_km": farmacia["distancia_km"],
                    "precio": inventario.precio
                })
    
    if not resultados:
        return RecomendacionResponse(
            consulta=solicitud.consulta,
            criterio=criterio,
            mejor_opcion=None,
            razon="No hay disponibilidad en droguerías cercanas",
            alternativas=[]
        )
    
    mejor_opcion_data = None
    razon = ""
    
    if criterio == "cercana":
        resultados.sort(key=lambda x: x["distancia_km"] if x["distancia_km"] else float('inf'))
        mejor_opcion_data = resultados[0]
        razon = f"Es la droguería más cercana a tu ubicación (a {mejor_opcion_data['distancia_km']} km)"
    
    elif criterio == "barata":
        resultados_con_precio = [r for r in resultados if r["precio"] is not None]
        if resultados_con_precio:
            resultados_con_precio.sort(key=lambda x: x["precio"])
            mejor_opcion_data = resultados_con_precio[0]
            razon = f"Es la opción más económica (${mejor_opcion_data['precio']:,.0f})"
        else:
            mejor_opcion_data = resultados[0]
            razon = "No hay información de precios, se muestra la opción más cercana"
    
    else:
        max_distancia = max([r["distancia_km"] for r in resultados if r["distancia_km"]]) or 1
        max_precio = max([r["precio"] for r in resultados if r["precio"]]) or 1
        
        for r in resultados:
            puntaje_distancia = 1 - (r["distancia_km"] / max_distancia) if r["distancia_km"] else 0.5
            puntaje_precio = 1 - (r["precio"] / max_precio) if r["precio"] else 0.5
            r["puntaje"] = puntaje_distancia * 0.6 + puntaje_precio * 0.4
        
        resultados.sort(key=lambda x: x["puntaje"], reverse=True)
        mejor_opcion_data = resultados[0]
        razon = "Mejor relación entre distancia y precio (balanceado)"
    
    mejor_opcion = ResultadoDrogueria(
        id=mejor_opcion_data["drogueria"].id,
        place_id=mejor_opcion_data["drogueria"].place_id,
        nombre=mejor_opcion_data["drogueria"].nombre,
        direccion=mejor_opcion_data["drogueria"].direccion,
        latitud=mejor_opcion_data["drogueria"].latitud,
        longitud=mejor_opcion_data["drogueria"].longitud,
        distancia_km=mejor_opcion_data["distancia_km"],
        precio=mejor_opcion_data["precio"],
        disponible=True,
        stock=mejor_opcion_data["inventario"].cantidad_stock,
        medicamento_nombre=mejor_opcion_data["medicamento"].nombre_comercial,
        medicamento_generico=mejor_opcion_data["medicamento"].nombre_generico,
        laboratorio=mejor_opcion_data["medicamento"].laboratorio,
        requiere_receta=mejor_opcion_data["medicamento"].requiere_receta,
        fuente=mejor_opcion_data["drogueria"].fuente
    )
    
    alternativas = []
    for r in resultados[:4]:
        if r["drogueria"].id != mejor_opcion_data["drogueria"].id:
            alternativas.append(ResultadoDrogueria(
                id=r["drogueria"].id,
                place_id=r["drogueria"].place_id,
                nombre=r["drogueria"].nombre,
                direccion=r["drogueria"].direccion,
                latitud=r["drogueria"].latitud,
                longitud=r["drogueria"].longitud,
                distancia_km=r["distancia_km"],
                precio=r["precio"],
                disponible=True,
                stock=r["inventario"].cantidad_stock,
                medicamento_nombre=r["medicamento"].nombre_comercial,
                requiere_receta=r["medicamento"].requiere_receta
            ))
    
    return RecomendacionResponse(
        consulta=solicitud.consulta,
        criterio=criterio,
        mejor_opcion=mejor_opcion,
        razon=razon,
        alternativas=alternativas[:3]
    )