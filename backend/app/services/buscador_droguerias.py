import httpx
from typing import List, Dict, Any, Optional
from math import radians, sin, cos, sqrt, asin

class BuscadorDroguerias:
    def __init__(self):
        self.url_base = "https://nominatim.openstreetmap.org/search"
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
        self, latitud: float, longitud: float, radio_km: float = 5.0, limite: int = 15
    ) -> List[Dict[str, Any]]:
        try:
            async with httpx.AsyncClient(timeout=15.0) as cliente:
                respuesta = await cliente.get(
                    self.url_base,
                    params={
                        "q": "farmacia",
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
    
    async def geocodificar_ubicacion(self, texto_ubicacion: str) -> Optional[Dict[str, Any]]:
        try:
            async with httpx.AsyncClient(timeout=10.0) as cliente:
                respuesta = await cliente.get(
                    self.url_base,
                    params={
                        "q": f"{texto_ubicacion}, Colombia",
                        "format": "json",
                        "limit": 1,
                        "countrycodes": "co"
                    },
                    headers={"User-Agent": self.user_agent}
                )
                
                if respuesta.status_code == 200:
                    datos = respuesta.json()
                    if datos and len(datos) > 0:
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