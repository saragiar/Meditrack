import asyncio
from math import asin, cos, radians, sin, sqrt
from typing import Any, Dict, List, Optional

import httpx

from app.config import configuracion


TIPOS_GOOGLE_EXCLUIDOS = {
    "pet_store",
    "veterinary_care",
    "store",
}

NOMBRES_GOOGLE_EXCLUIDOS = (
    "doctor pet",
    "mascota",
    "mascotas",
    "veterin",
    "pet ",
)


class BuscadorDroguerias:
    def __init__(self):
        self.url_nominatim = "https://nominatim.openstreetmap.org/search"
        self.url_overpass = "https://overpass-api.de/api/interpreter"
        self.url_google_places = "https://places.googleapis.com/v1/places:searchNearby"
        self.url_google_geocode = "https://maps.googleapis.com/maps/api/geocode/json"
        self.user_agent = "MediTrack/1.0 (contacto@meditrack.com)"

    def calcular_distancia(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        radio = 6371
        lat1_rad = radians(lat1)
        lat2_rad = radians(lat2)
        delta_lat = radians(lat2 - lat1)
        delta_lon = radians(lon2 - lon1)
        a = sin(delta_lat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon / 2) ** 2
        c = 2 * asin(sqrt(a))
        return radio * c

    async def buscar_farmacias_cercanas(
        self,
        latitud: float,
        longitud: float,
        radio_km: float = 5.0,
        limite: int = 15,
        proveedor: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        proveedor = proveedor or configuracion.PROVEEDOR_GEOCODIFICACION
        if proveedor == "google" and configuracion.GOOGLE_MAPS_API_KEY:
            return await self._buscar_google_places(latitud, longitud, radio_km, limite)
        return await self._buscar_openstreetmap(latitud, longitud, radio_km, limite)

    async def _buscar_openstreetmap(
        self,
        latitud: float,
        longitud: float,
        radio_km: float,
        limite: int,
    ) -> List[Dict[str, Any]]:
        resultados = await self._buscar_overpass(latitud, longitud, radio_km, limite)
        if resultados:
            return resultados
        return await self._buscar_nominatim(latitud, longitud, radio_km, limite)

    async def _buscar_overpass(
        self,
        latitud: float,
        longitud: float,
        radio_km: float,
        limite: int,
    ) -> List[Dict[str, Any]]:
        radio_metros = max(1000, int(radio_km * 1000))
        consulta = f"""
        [out:json][timeout:25];
        (
          node["amenity"="pharmacy"](around:{radio_metros},{latitud},{longitud});
          way["amenity"="pharmacy"](around:{radio_metros},{latitud},{longitud});
          relation["amenity"="pharmacy"](around:{radio_metros},{latitud},{longitud});
          node["shop"="chemist"](around:{radio_metros},{latitud},{longitud});
          way["shop"="chemist"](around:{radio_metros},{latitud},{longitud});
          relation["shop"="chemist"](around:{radio_metros},{latitud},{longitud});
        );
        out center tags;
        """

        try:
            async with httpx.AsyncClient(timeout=30.0) as cliente:
                respuesta = await cliente.post(
                    self.url_overpass,
                    content=consulta.strip(),
                    headers={
                        "User-Agent": self.user_agent,
                        "Content-Type": "text/plain; charset=utf-8",
                    },
                )

                if respuesta.status_code != 200:
                    return []

                datos = respuesta.json()
                farmacias = []
                vistos = set()

                for lugar in datos.get("elements", []):
                    tags = lugar.get("tags", {})
                    centro = lugar.get("center", {})
                    lat_lugar = lugar.get("lat", centro.get("lat"))
                    lon_lugar = lugar.get("lon", centro.get("lon"))
                    if lat_lugar is None or lon_lugar is None:
                        continue

                    distancia = self.calcular_distancia(latitud, longitud, float(lat_lugar), float(lon_lugar))
                    if distancia > radio_km:
                        continue

                    nombre = (
                        tags.get("name")
                        or tags.get("brand")
                        or tags.get("operator")
                    )
                    if not nombre:
                        continue
                    direccion = self._direccion_desde_tags(tags)
                    place_id = f"osm_{lugar.get('type', 'node')}_{lugar.get('id')}"

                    if place_id in vistos:
                        continue
                    vistos.add(place_id)

                    farmacias.append(
                        {
                            "place_id": place_id,
                            "nombre": nombre,
                            "direccion": direccion,
                            "latitud": str(lat_lugar),
                            "longitud": str(lon_lugar),
                            "distancia_km": round(distancia, 2),
                            "fuente": "openstreetmap",
                        }
                    )

                farmacias.sort(key=lambda item: item["distancia_km"])
                return farmacias[:limite]
        except Exception as error:
            print(f"Error buscando farmacias con Overpass: {error}")
            return []

    async def _buscar_nominatim(
        self,
        latitud: float,
        longitud: float,
        radio_km: float,
        limite: int,
    ) -> List[Dict[str, Any]]:
        try:
            async with httpx.AsyncClient(timeout=20.0) as cliente:
                respuesta = await cliente.get(
                    self.url_nominatim,
                    params={
                        "q": "farmacia drogueria",
                        "format": "json",
                        "limit": max(limite * 4, 25),
                        "addressdetails": 1,
                        "countrycodes": "co",
                        "viewbox": f"{longitud-0.18},{latitud-0.18},{longitud+0.18},{latitud+0.18}",
                        "bounded": 1,
                    },
                    headers={"User-Agent": self.user_agent},
                )

                if respuesta.status_code != 200:
                    return []

                datos = respuesta.json()
                farmacias = []
                vistos = set()

                for lugar in datos:
                    lat_lugar = float(lugar["lat"])
                    lon_lugar = float(lugar["lon"])
                    distancia = self.calcular_distancia(latitud, longitud, lat_lugar, lon_lugar)

                    if distancia > radio_km:
                        continue

                    place_id = str(lugar.get("osm_id", lugar.get("place_id")))
                    if place_id in vistos:
                        continue
                    vistos.add(place_id)

                    farmacias.append(
                        {
                            "place_id": place_id,
                            "nombre": lugar.get("display_name", "").split(",")[0] or "Drogueria",
                            "direccion": lugar.get("display_name", "Direccion no disponible"),
                            "latitud": str(lat_lugar),
                            "longitud": str(lon_lugar),
                            "distancia_km": round(distancia, 2),
                            "fuente": "openstreetmap",
                        }
                    )

                farmacias.sort(key=lambda item: item["distancia_km"])
                return farmacias[:limite]
        except Exception as error:
            print(f"Error buscando farmacias con Nominatim: {error}")
            return []

    def _direccion_desde_tags(self, tags: Dict[str, Any]) -> str:
        partes = []
        calle = " ".join(
            fragmento
            for fragmento in [
                tags.get("addr:street"),
                tags.get("addr:housenumber"),
            ]
            if fragmento
        ).strip()
        if calle:
            partes.append(calle)

        for clave in ["addr:suburb", "addr:neighbourhood", "addr:city", "addr:state"]:
            valor = tags.get(clave)
            if valor and valor not in partes:
                partes.append(valor)

        return ", ".join(partes) if partes else "Direccion no disponible"

    def _es_resultado_google_farmacia_valido(self, lugar: Dict[str, Any]) -> bool:
        display_name = ((lugar.get("displayName") or {}).get("text") or "").strip()
        primary_type = str(lugar.get("primaryType") or "").strip().lower()
        tipos = [str(tipo).strip().lower() for tipo in (lugar.get("types") or []) if str(tipo).strip()]
        nombre_limpio = display_name.lower()

        if display_name.lower().startswith("chij"):
            return False
        if any(fragmento in nombre_limpio for fragmento in NOMBRES_GOOGLE_EXCLUIDOS):
            return False
        if primary_type in TIPOS_GOOGLE_EXCLUIDOS:
            return False
        if any(tipo in TIPOS_GOOGLE_EXCLUIDOS for tipo in tipos):
            return False
        if primary_type and primary_type != "pharmacy":
            return False
        if "pharmacy" not in tipos and primary_type != "pharmacy":
            return False
        return True

    async def _buscar_google_places(
        self,
        latitud: float,
        longitud: float,
        radio_km: float,
        limite: int,
    ) -> List[Dict[str, Any]]:
        try:
            async with httpx.AsyncClient(timeout=15.0) as cliente:
                respuesta = await cliente.post(
                    self.url_google_places,
                    headers={
                        "Content-Type": "application/json",
                        "X-Goog-Api-Key": configuracion.GOOGLE_MAPS_API_KEY,
                        "X-Goog-FieldMask": "places.id,places.displayName,places.formattedAddress,places.location,places.primaryType,places.types",
                    },
                    json={
                        "includedPrimaryTypes": ["pharmacy"],
                        "maxResultCount": min(max(limite, 1), 20),
                        "rankPreference": "DISTANCE",
                        "locationRestriction": {
                            "circle": {
                                "center": {
                                    "latitude": latitud,
                                    "longitude": longitud,
                                },
                                "radius": float(radio_km * 1000),
                            }
                        },
                    },
                )

                if respuesta.status_code != 200:
                    print(f"Error Google Places Nearby (status {respuesta.status_code}): {respuesta.text[:500]}")
                    return []

                datos = respuesta.json()
                farmacias = []
                for lugar in datos.get("places", []):
                    if not self._es_resultado_google_farmacia_valido(lugar):
                        continue

                    place_id = lugar.get("id")
                    if not place_id:
                        continue

                    geometria = lugar.get("location", {})
                    lat_lugar = geometria.get("latitude")
                    lon_lugar = geometria.get("longitude")
                    if lat_lugar is None or lon_lugar is None:
                        continue

                    nombre = (
                        (lugar.get("displayName") or {}).get("text")
                        or lugar.get("formattedAddress")
                        or "Drogueria"
                    )
                    direccion = lugar.get("formattedAddress", "Direccion no disponible")
                    distancia = self.calcular_distancia(latitud, longitud, float(lat_lugar), float(lon_lugar))
                    farmacias.append(
                        {
                            "place_id": place_id,
                            "nombre": nombre,
                            "direccion": direccion,
                            "latitud": str(lat_lugar),
                            "longitud": str(lon_lugar),
                            "distancia_km": round(distancia, 2),
                            "fuente": "google",
                        }
                    )

                farmacias.sort(key=lambda item: item["distancia_km"])
                return farmacias[:limite]
        except Exception as error:
            print(f"Error buscando farmacias en Google Places: {error}")
            return []

    async def geocodificar_ubicacion(self, texto_ubicacion: str) -> Optional[Dict[str, Any]]:
        try:
            async with httpx.AsyncClient(timeout=10.0) as cliente:
                respuesta = await cliente.get(
                    self.url_google_geocode
                    if configuracion.PROVEEDOR_GEOCODIFICACION == "google" and configuracion.GOOGLE_MAPS_API_KEY
                    else self.url_nominatim,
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
                    headers={"User-Agent": self.user_agent},
                )

                if respuesta.status_code != 200:
                    return None

                datos = respuesta.json()
                if configuracion.PROVEEDOR_GEOCODIFICACION == "google" and configuracion.GOOGLE_MAPS_API_KEY:
                    resultados = datos.get("results", [])
                    if resultados:
                        resultado = resultados[0]
                        ubicacion = resultado["geometry"]["location"]
                        return {
                            "latitud": float(ubicacion["lat"]),
                            "longitud": float(ubicacion["lng"]),
                            "nombre_mostrar": resultado.get("formatted_address", texto_ubicacion),
                        }
                elif datos and len(datos) > 0:
                    resultado = datos[0]
                    return {
                        "latitud": float(resultado["lat"]),
                        "longitud": float(resultado["lon"]),
                        "nombre_mostrar": resultado.get("display_name", texto_ubicacion),
                    }
                return None
        except Exception as error:
            print(f"Error geocodificando: {error}")
            return None


buscador_droguerias = BuscadorDroguerias()
