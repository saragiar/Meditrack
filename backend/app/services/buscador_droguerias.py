import asyncio
import httpx
from typing import List, Dict, Any, Optional
from math import radians, sin, cos, sqrt, asin
from app.config import configuracion

class BuscadorDroguerias:
    def __init__(self):
        self.url_osm = "https://nominatim.openstreetmap.org/search"
        self.url_google_places = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
        self.url_google_geocode = "https://maps.googleapis.com/maps/api/geocode/json"
        self.user_agent = "MediTrack/1.0 (contacto@meditrack.com)"
    
    def calcular_distancia(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        R = 6371
        lat1_rad = radians(lat1)
        lat2_rad = radians(lat2)
        delta_lat = radians(lat2 - lat1)
        delta_lon = radians(lon2 - lon1)
        a = sin(delta_lat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon / 2) ** 2
        c = 2 * asin(sqrt(a))
        return R * c
    
    async def buscar_farmacias_cercanas(
        self, latitud: float, longitud: float, radio_km: float = 5.0, limite: int = 15,
        proveedor: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        proveedor = proveedor or configuracion.PROVEEDOR_GEOCODIFICACION
        if proveedor == "google" and configuracion.GOOGLE_MAPS_API_KEY:
            return await self._buscar_google_places(latitud, longitud, radio_km, limite)
        return await self._buscar_openstreetmap(latitud, longitud, radio_km, limite)

    async def _buscar_openstreetmap(
        self, latitud: float, longitud: float, radio_km: float, limite: int
    ) -> List[Dict[str, Any]]:
        try:
            async with httpx.AsyncClient(timeout=15.0) as cliente:
                respuesta = await cliente.get(
                    self.url_osm,
                    params={
                        "q": "farmacia drogueria",
                        "format": "json",
                        "limit": limite * 3,
                        "addressdetails": 1,
                        "countrycodes": "co",
                        "viewbox": f"{longitud-0.15},{latitud-0.15},{longitud+0.15},{latitud+0.15}",
                        "bounded": 1
                    },
                    headers={"User-Agent": self.user_agent}
                )
                
                if respuesta.status_code != 200:
                    return []
                
                datos = respuesta.json()
                farmacias = []
                
                for lugar in datos:
                    nombre = lugar.get("display_name", "").split(",")[0]
                    lat_lugar = float(lugar["lat"])
                    lon_lugar = float(lugar["lon"])
                    distancia = self.calcular_distancia(latitud, longitud, lat_lugar, lon_lugar)
                    
                    if distancia <= radio_km:
                        farmacias.append({
                            "place_id": str(lugar.get("osm_id", lugar.get("place_id"))),
                            "nombre": nombre,
                            "direccion": lugar.get("display_name", "Dirección no disponible"),
                            "latitud": str(lat_lugar),
                            "longitud": str(lon_lugar),
                            "distancia_km": round(distancia, 2),
                            "fuente": "openstreetmap"
                        })
                
                farmacias.sort(key=lambda x: x["distancia_km"])
                return farmacias[:limite]
                
        except Exception as e:
            print(f"Error buscando farmacias: {str(e)}")
            return []

    async def _buscar_google_places(
        self, latitud: float, longitud: float, radio_km: float, limite: int
    ) -> List[Dict[str, Any]]:
        try:
            farmacias = []
            token_siguiente = None
            async with httpx.AsyncClient(timeout=15.0) as cliente:
                while len(farmacias) < limite:
                    parametros = {
                        "location": f"{latitud},{longitud}",
                        "radius": int(radio_km * 1000),
                        "type": "pharmacy",
                        "keyword": "drogueria farmacia",
                        "key": configuracion.GOOGLE_MAPS_API_KEY,
                    }
                    if token_siguiente:
                        await asyncio.sleep(2)
                        parametros = {
                            "pagetoken": token_siguiente,
                            "key": configuracion.GOOGLE_MAPS_API_KEY,
                        }

                    respuesta = await cliente.get(self.url_google_places, params=parametros)

                    if respuesta.status_code != 200:
                        return farmacias[:limite]

                    datos = respuesta.json()
                    for lugar in datos.get("results", []):
                        place_id = lugar.get("place_id")
                        if not place_id:
                            continue
                        geometria = lugar.get("geometry", {}).get("location", {})
                        lat_lugar = geometria.get("lat")
                        lon_lugar = geometria.get("lng")
                        if lat_lugar is None or lon_lugar is None:
                            continue

                        distancia = self.calcular_distancia(latitud, longitud, lat_lugar, lon_lugar)
                        farmacias.append({
                            "place_id": place_id,
                            "nombre": lugar.get("name", "Drogueria"),
                            "direccion": lugar.get("vicinity", "Direccion no disponible"),
                            "latitud": str(lat_lugar),
                            "longitud": str(lon_lugar),
                            "distancia_km": round(distancia, 2),
                            "fuente": "google",
                        })

                    token_siguiente = datos.get("next_page_token")
                    if not token_siguiente:
                        break

                farmacias.sort(key=lambda x: x["distancia_km"])
                return farmacias[:limite]
        except Exception as e:
            print(f"Error buscando farmacias en Google Places: {str(e)}")
            return []
    
    async def geocodificar_ubicacion(self, texto_ubicacion: str) -> Optional[Dict[str, Any]]:
        try:
            async with httpx.AsyncClient(timeout=10.0) as cliente:
                respuesta = await cliente.get(
                    self.url_google_geocode if configuracion.PROVEEDOR_GEOCODIFICACION == "google" and configuracion.GOOGLE_MAPS_API_KEY else self.url_osm,
                    params={
                        **(
                            {
                                "address": f"{texto_ubicacion}, Colombia",
                                "key": configuracion.GOOGLE_MAPS_API_KEY,
                            }
                            if configuracion.PROVEEDOR_GEOCODIFICACION == "google" and configuracion.GOOGLE_MAPS_API_KEY
                            else {
                                "q": f"{texto_ubicacion}, Colombia",
                                "format": "json",
                                "limit": 1,
                                "countrycodes": "co",
                            }
                        )
                    },
                    headers={"User-Agent": self.user_agent}
                )
                
                if respuesta.status_code == 200:
                    datos = respuesta.json()
                    if configuracion.PROVEEDOR_GEOCODIFICACION == "google" and configuracion.GOOGLE_MAPS_API_KEY:
                        resultados = datos.get("results", [])
                        if resultados:
                            resultado = resultados[0]
                            ubicacion = resultado["geometry"]["location"]
                            return {
                                "latitud": float(ubicacion["lat"]),
                                "longitud": float(ubicacion["lng"]),
                                "nombre_mostrar": resultado.get("formatted_address", texto_ubicacion)
                            }
                    elif datos and len(datos) > 0:
                        resultado = datos[0]
                        return {
                            "latitud": float(resultado["lat"]),
                            "longitud": float(resultado["lon"]),
                            "nombre_mostrar": resultado.get("display_name", texto_ubicacion)
                        }
                return None
        except Exception as e:
            print(f"Error geocodificando: {str(e)}")
            return None

buscador_droguerias = BuscadorDroguerias()
