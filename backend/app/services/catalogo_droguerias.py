import re
import unicodedata
from typing import Any, Dict, List, Optional


CATALOGO_CURADO: Dict[str, List[Dict[str, str]]] = {
    "marinilla": [
        {
            "nombre": "Drogueria La Dalia",
            "direccion": "Calle 23 #30B-08, Barrio La Dalia, Marinilla, Antioquia, Colombia",
            "telefono": "(4) 5483944",
        },
        {
            "nombre": "Drogueria Nueva Luz",
            "direccion": "Calle 29 #30-66, Barrio Central, Marinilla, Antioquia, Colombia",
            "telefono": "(4) 5692215",
        },
        {
            "nombre": "Drogueria El Cid",
            "direccion": "Calle 29 #32-50, Sector Industrial, Marinilla, Antioquia, Colombia",
            "telefono": "(4) 5488485",
        },
        {
            "nombre": "Drogueria El Boticario",
            "direccion": "Calle 29 #34-02, Barrio Margaritas, Marinilla, Antioquia, Colombia",
            "telefono": "(4) 5481466",
        },
        {
            "nombre": "Farmacia Umi Ltda",
            "direccion": "Calle 30 #30-47, Centro, Marinilla, Antioquia, Colombia",
            "telefono": "(4) 5690430",
        },
        {
            "nombre": "Drogueria Auxiliadora H.C",
            "direccion": "Calle 30 #40-13, Barrio Maria Auxiliadora, Marinilla, Antioquia, Colombia",
            "telefono": "(4) 6100328",
        },
        {
            "nombre": "Macrodrogas Parque Principal",
            "direccion": "Calle 31 #30B-12, Barrio Parque Principal, Marinilla, Antioquia, Colombia",
            "telefono": "(4) 5484011",
        },
        {
            "nombre": "Droguerias Smart #10",
            "direccion": "Carrera 30 #30-04, Barrio Marinilla Parque, Marinilla, Antioquia, Colombia",
            "telefono": "(4) 5480607",
        },
        {
            "nombre": "Drofarma M.X.S",
            "direccion": "Carrera 30 #28-97, Marinilla, Antioquia, Colombia",
            "telefono": "3108455164",
        },
        {
            "nombre": "Drogueria Servidrogas",
            "direccion": "Carrera 31 #25-02, Barrio La Dalia, Marinilla, Antioquia, Colombia",
            "telefono": "(4) 5691314",
        },
        {
            "nombre": "Drogueria Vida Sana Siglo XXI",
            "direccion": "Carrera 31 Calle 17-51, Barrio La Dalia, Marinilla, Antioquia, Colombia",
            "telefono": "(4) 5483292",
        },
        {
            "nombre": "Drogueria Unidad Medica Integral Umi",
            "direccion": "Carrera 32A Calle 30-26, Barrio Antonia Santos, Marinilla, Antioquia, Colombia",
            "telefono": "(4) 5483838",
        },
        {
            "nombre": "Drogueria Domifarm",
            "direccion": "Carrera 36 #25-33, Marinilla, Antioquia, Colombia",
            "telefono": "(4) 5450992",
        },
        {
            "nombre": "Droguerias Macrodrogas Maria Auxiliadora",
            "direccion": "Calle 30 #38-55, Barrio Maria Auxiliadora, Marinilla, Antioquia, Colombia",
            "telefono": "(4) 5691828",
        },
        {
            "nombre": "Drogueria Colsubsidio Marinilla",
            "direccion": "Calle 26 #28-30 Local 3, Marinilla, Antioquia, Colombia",
            "telefono": "3228658116",
        },
        {
            "nombre": "Drogueria Mas Salud Marinilla",
            "direccion": "Carrera 31 #24-36, Marinilla, Antioquia, Colombia",
            "telefono": "3203671331",
        },
    ]
}


def _slugify(valor: str) -> str:
    normalizado = unicodedata.normalize("NFD", valor.lower())
    sin_tildes = "".join(caracter for caracter in normalizado if unicodedata.category(caracter) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", sin_tildes).strip("-")


def tiene_catalogo_curado(ciudad_slug: Optional[str]) -> bool:
    return bool(ciudad_slug and CATALOGO_CURADO.get(ciudad_slug))


async def obtener_droguerias_curadas_ciudad(ciudad: Dict[str, Any], buscador, limite: int) -> List[Dict[str, Any]]:
    ciudad_slug = ciudad["slug"]
    entradas = CATALOGO_CURADO.get(ciudad_slug, [])
    resultados: List[Dict[str, Any]] = []

    for indice, entrada in enumerate(entradas[:limite], start=1):
        geocodificada = await buscador.geocodificar_ubicacion(entrada["direccion"])
        latitud = float(geocodificada["latitud"]) if geocodificada else None
        longitud = float(geocodificada["longitud"]) if geocodificada else None
        distancia = (
            buscador.calcular_distancia(float(ciudad["latitud"]), float(ciudad["longitud"]), latitud, longitud)
            if latitud is not None and longitud is not None
            else 999.0
        )
        resultados.append(
            {
                "place_id": f"curado_{ciudad_slug}_{indice}_{_slugify(entrada['nombre'])}",
                "nombre": entrada["nombre"],
                "direccion": entrada["direccion"],
                "telefono": entrada.get("telefono"),
                "latitud": str(latitud) if latitud is not None else None,
                "longitud": str(longitud) if longitud is not None else None,
                "distancia_km": round(distancia, 2),
                "fuente": "catalogo-curado",
            }
        )

    resultados.sort(key=lambda item: item["distancia_km"])
    return resultados[:limite]
