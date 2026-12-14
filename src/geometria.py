"""Geometría provincial INEC DPA 2020 y unión estricta con el cuadro 18."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path


PALETTE = ("#E8F2FC", "#D2E6F8", "#B7D7F1", "#91C1E7", "#69A9DA",
           "#438FCB", "#2875B4", "#185D99", "#104778", "#0B315A")


def normalizar(nombre: str) -> str:
    plain = unicodedata.normalize("NFKD", nombre.casefold())
    return re.sub(r"\s+", " ", "".join(c for c in plain if not unicodedata.combining(c))).strip()


def color(valor: float, minimo: float, maximo: float) -> str:
    position = 0 if maximo == minimo else (valor - minimo) / (maximo - minimo)
    return PALETTE[min(len(PALETTE) - 1, max(0, int(position * (len(PALETTE) - 1))))]


def cargar_mapa(path: Path, registros: list[dict], indicador: str,
                seleccion: str | None = None) -> dict:
    """Exige 24 polígonos y una unión 1:1 antes de preparar propiedades de lectura."""
    data = json.loads(path.read_text(encoding="utf-8"))
    features = data.get("features", [])
    if data.get("type") != "FeatureCollection" or len(features) != 24:
        raise ValueError(f"Geometría: se esperaban 24 polígonos; hay {len(features)}")
    by_name = {normalizar(r["provincia"]): r for r in registros}
    if len(registros) != 24 or len(by_name) != 24:
        raise ValueError("Cuadro 18: las 24 provincias deben tener nombres únicos")
    codes = set()
    source_names = set()
    values = [float(r[indicador]) for r in registros]
    minimo, maximo = min(values), max(values)
    output = []
    for feature in features:
        props = feature["properties"]
        code = props["provincia"]
        name = normalizar(props["nom_pro"])
        if code not in {f"{i:02d}" for i in range(1, 25)} or code in codes:
            raise ValueError(f"Código provincial inválido o duplicado: {code}")
        if name in source_names or name not in by_name:
            raise ValueError(f"Provincia sin unión única: {props['nom_pro']}")
        geometry = feature["geometry"]
        if geometry.get("type") not in {"Polygon", "MultiPolygon"} or not geometry.get("coordinates"):
            raise ValueError(f"Geometría no poligonal: {props['nom_pro']}")
        row = by_name[name]
        selected = row["provincia"] == seleccion
        output.append({
            "type": "Feature", "geometry": geometry,
            "properties": {
                "provincia": row["provincia"], "codigo": code,
                "vehiculos": int(row["vehiculos"]), "poblacion": int(row["poblacion"]),
                "tasa": float(row["tasa_por_1000"]),
                "vehiculos_texto": f"{int(row['vehiculos']):,}".replace(",", "."),
                "poblacion_texto": f"{int(row['poblacion']):,}".replace(",", "."),
                "tasa_texto": f"{float(row['tasa_por_1000']):,.2f}".replace(",", "¤").replace(".", ",").replace("¤", "."),
                "fill_color": list(bytes.fromhex(color(float(row[indicador]), minimo, maximo)[1:])),
                "line_color": [201, 121, 54] if selected else [255, 255, 255],
                "line_width": 4 if selected else 1,
            },
        })
        codes.add(code)
        source_names.add(name)
    if source_names != set(by_name):
        raise ValueError(f"Faltan provincias en geometría: {set(by_name) - source_names}")
    return {"type": "FeatureCollection", "features": output}


def provincia_seleccionada(event: dict | None) -> str | None:
    """Lee el objeto elegido por GeoJsonLayer; no cambia un filtro fuera del mapa."""
    objects = (event or {}).get("selection", {}).get("objects", {})
    picked = objects.get("provincias", [])
    if not picked:
        return None
    feature = picked[0]
    return feature.get("properties", feature).get("provincia")
