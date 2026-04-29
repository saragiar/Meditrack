from math import asin, cos, radians, sin, sqrt
from typing import Dict, List, Optional


CIUDADES_COLOMBIA: List[Dict] = [
    {"slug": "bogota", "nombre": "Bogota", "departamento": "Distrito Capital", "latitud": 4.710989, "longitud": -74.072092, "radio_busqueda_km": 10},
    {"slug": "medellin", "nombre": "Medellin", "departamento": "Antioquia", "latitud": 6.244203, "longitud": -75.581212, "radio_busqueda_km": 10},
    {"slug": "marinilla", "nombre": "Marinilla", "departamento": "Antioquia", "latitud": 6.17358, "longitud": -75.33621, "radio_busqueda_km": 8},
    {"slug": "rionegro", "nombre": "Rionegro", "departamento": "Antioquia", "latitud": 6.15515, "longitud": -75.37371, "radio_busqueda_km": 8},
    {"slug": "cali", "nombre": "Cali", "departamento": "Valle del Cauca", "latitud": 3.451647, "longitud": -76.531985, "radio_busqueda_km": 10},
    {"slug": "barranquilla", "nombre": "Barranquilla", "departamento": "Atlantico", "latitud": 10.96854, "longitud": -74.78132, "radio_busqueda_km": 10},
    {"slug": "cartagena", "nombre": "Cartagena", "departamento": "Bolivar", "latitud": 10.391049, "longitud": -75.479426, "radio_busqueda_km": 10},
    {"slug": "bucaramanga", "nombre": "Bucaramanga", "departamento": "Santander", "latitud": 7.119349, "longitud": -73.122742, "radio_busqueda_km": 8},
    {"slug": "pereira", "nombre": "Pereira", "departamento": "Risaralda", "latitud": 4.808717, "longitud": -75.690601, "radio_busqueda_km": 8},
    {"slug": "manizales", "nombre": "Manizales", "departamento": "Caldas", "latitud": 5.070275, "longitud": -75.513817, "radio_busqueda_km": 8},
    {"slug": "armenia", "nombre": "Armenia", "departamento": "Quindio", "latitud": 4.535, "longitud": -75.675689, "radio_busqueda_km": 8},
    {"slug": "cucuta", "nombre": "Cucuta", "departamento": "Norte de Santander", "latitud": 7.889097, "longitud": -72.496689, "radio_busqueda_km": 8},
    {"slug": "santa-marta", "nombre": "Santa Marta", "departamento": "Magdalena", "latitud": 11.240355, "longitud": -74.211023, "radio_busqueda_km": 8},
    {"slug": "ibague", "nombre": "Ibague", "departamento": "Tolima", "latitud": 4.438889, "longitud": -75.232222, "radio_busqueda_km": 8},
    {"slug": "neiva", "nombre": "Neiva", "departamento": "Huila", "latitud": 2.9273, "longitud": -75.28189, "radio_busqueda_km": 8},
    {"slug": "pasto", "nombre": "Pasto", "departamento": "Narino", "latitud": 1.21361, "longitud": -77.28111, "radio_busqueda_km": 8},
    {"slug": "villavicencio", "nombre": "Villavicencio", "departamento": "Meta", "latitud": 4.142002, "longitud": -73.626645, "radio_busqueda_km": 8},
    {"slug": "monteria", "nombre": "Monteria", "departamento": "Cordoba", "latitud": 8.74898, "longitud": -75.88143, "radio_busqueda_km": 8},
]

CIUDADES_PRINCIPALES = [
    "bogota",
    "medellin",
    "marinilla",
    "cali",
    "barranquilla",
    "cartagena",
    "bucaramanga",
    "pereira",
]


def listar_ciudades() -> List[Dict]:
    return CIUDADES_COLOMBIA


def listar_ciudades_principales() -> List[Dict]:
    return [ciudad for ciudad in CIUDADES_COLOMBIA if ciudad["slug"] in CIUDADES_PRINCIPALES]


def obtener_ciudad(valor: Optional[str]) -> Optional[Dict]:
    if not valor:
        return None

    normalizado = valor.strip().lower()
    for ciudad in CIUDADES_COLOMBIA:
        if normalizado in {ciudad["slug"], ciudad["nombre"].lower()}:
            return ciudad
    return None


def buscar_ciudades(consulta: Optional[str]) -> List[Dict]:
    if not consulta:
        return listar_ciudades()

    normalizado = consulta.strip().lower()
    return [
        ciudad for ciudad in CIUDADES_COLOMBIA
        if normalizado in ciudad["slug"] or normalizado in ciudad["nombre"].lower() or normalizado in ciudad["departamento"].lower()
    ]


def _distancia_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radio = 6371
    lat1_rad = radians(lat1)
    lat2_rad = radians(lat2)
    delta_lat = radians(lat2 - lat1)
    delta_lon = radians(lon2 - lon1)
    a = sin(delta_lat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon / 2) ** 2
    c = 2 * asin(sqrt(a))
    return radio * c


def obtener_ciudad_cercana(latitud: float, longitud: float, max_distancia_km: float = 15) -> Optional[Dict]:
    mejor_ciudad = None
    mejor_distancia = None

    for ciudad in CIUDADES_COLOMBIA:
        distancia = _distancia_km(latitud, longitud, float(ciudad["latitud"]), float(ciudad["longitud"]))
        if mejor_distancia is None or distancia < mejor_distancia:
            mejor_ciudad = ciudad
            mejor_distancia = distancia

    if mejor_ciudad and mejor_distancia is not None and mejor_distancia <= max_distancia_km:
        return mejor_ciudad
    return None
