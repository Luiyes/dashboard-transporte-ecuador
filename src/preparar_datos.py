"""Prepara los tabulados de vehículos matriculados ESTRA 2025.

Uso: python src/preparar_datos.py
No escribe en data/original. Valida todo antes de publicar las salidas.
"""

from __future__ import annotations

import csv
import hashlib
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "data" / "original" / "2025_ESTRA_TABULADOS_EXCEL"
OUTPUT_DIR = ROOT / "data" / "procesada"
REPORT = ROOT / "informe" / "preprocesamiento.md"
EXPECTED_2024 = 3_138_562
EXPECTED_2025 = 3_313_390
EXPECTED_POPULATION = 18_103_660
SERVICES = ("Particular", "Alquiler", "Estado", "Otros")
OUTPUTS = {
    "serie": ("serie_provincial.csv", ("anio", "provincia", "vehiculos")),
    "clase": ("clase_por_provincia_2025.csv", ("provincia", "clase", "vehiculos")),
    "prov_comb": (
        "combustible_servicio_por_provincia_2025.csv",
        ("provincia", "combustible", "servicio", "vehiculos"),
    ),
    "class_comb": (
        "combustible_servicio_por_clase_2025.csv",
        ("clase", "combustible", "servicio", "vehiculos"),
    ),
    "tasas": (
        "tasa_provincial_2025.csv",
        ("provincia", "vehiculos", "poblacion", "tasa_por_1000"),
    ),
}
CONTROL_FIELDS = (
    "cuadro", "tipo", "anio", "provincia", "clase", "combustible",
    "servicio", "vehiculos", "poblacion", "tasa_por_1000",
)
CHANGE_FIELDS = ("cuadro", "celda", "campo", "original", "normalizado", "motivo")
NOTE_FIELDS = ("cuadro", "celda", "texto")


class DataError(Exception):
    """Indica un cambio de estructura o una conciliación fallida."""


def plain(value: object) -> str:
    return "".join(
        char for char in unicodedata.normalize("NFD", str(value or "").casefold())
        if unicodedata.category(char) != "Mn"
    ).strip()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise DataError(message)


def integer(value: object, cuadro: str, cell: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or int(value) != value:
        raise DataError(f"Cuadro {cuadro}, {cell}: se esperaba entero; recibido {value!r}")
    return int(value)


def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def find_source() -> Path:
    matches = list(SOURCE_DIR.glob("1.2025_TABULADOS_*_ESTRA_ANUAL.xlsx"))
    require(len(matches) == 1, f"Se esperaba un libro de vehículos; encontrados: {matches}")
    require("VEHÍCULOS_MATRICULADOS" in matches[0].name, f"Libro inesperado: {matches[0]}")
    return matches[0]


class Preparation:
    def __init__(self, workbook):
        self.workbook = workbook
        self.data = {name: [] for name in OUTPUTS}
        self.controls: list[dict] = []
        self.changes: list[dict] = []
        self.notes: list[dict] = []
        self.passed: list[str] = []
        self.errors: list[str] = []
        self.raw: dict[str, dict] = {}

    def sheet(self, number: str, first: str, second: str) -> tuple:
        require(number in self.workbook.sheetnames, f"Falta hoja {number}")
        sheet = self.workbook[number]
        require(
            plain(sheet.cell(2, 1).value) == plain(first)
            and plain(sheet.cell(2, 2).value) == plain(second),
            f"Cuadro {number}: encabezado inesperado en A2:B2: "
            f"{sheet.cell(2, 1).value!r}, {sheet.cell(2, 2).value!r}",
        )
        return sheet, 4 if number != "18" else 3

    def change(self, cuadro: str, cell: str, field: str, original: str,
               normalized: str, reason: str) -> None:
        self.changes.append(dict(cuadro=cuadro, celda=cell, campo=field,
                                 original=original, normalizado=normalized, motivo=reason))

    def label(self, value: object, cuadro: str, cell: str, field: str) -> str:
        require(isinstance(value, str) and value.strip(),
                f"Cuadro {cuadro}, {cell}: etiqueta {field} vacía")
        original = value.strip()
        normalized = "SUV" if field == "clase" and plain(original) == "suv" else original
        if field == "servicio" and plain(original) == "otros1":
            normalized = "Otros"
        if normalized != original:
            reason = ("Unificar la grafía de la clase SUV" if field == "clase" else
                      "Eliminar el marcador de nota 1 del servicio Otros")
            self.change(cuadro, cell, field, original, normalized, reason)
        return normalized

    def add_control(self, cuadro: str, tipo: str, vehiculos: int, **dimensions) -> None:
        row = {field: "" for field in CONTROL_FIELDS}
        row.update(cuadro=cuadro, tipo=tipo, vehiculos=vehiculos, **dimensions)
        self.controls.append(row)

    @staticmethod
    def body_rows(sheet, start: int):
        found = False
        for row in range(start, sheet.max_row + 1):
            first = sheet.cell(row, 1).value
            if first is None or str(first).strip() == "":
                if found:
                    break
                continue
            if plain(first).startswith(("elaboracion:", "fuente:", "nota ",
                                        "datos ", "proyecciones de")):
                break
            found = True
            yield row

    def collect_notes(self, number: str) -> None:
        sheet = self.workbook[number]
        for row in range(4, sheet.max_row + 1):
            value = sheet.cell(row, 1).value
            if not isinstance(value, str):
                continue
            if plain(value).startswith(("elaboracion:", "fuente:", "nota ",
                                        "datos ", "proyecciones de")):
                self.notes.append(dict(cuadro=number, celda=f"A{row}", texto=value.strip()))

    def series(self) -> None:
        sheet, start = self.sheet("1", "Provincia", "Años")
        years = []
        for col in range(2, sheet.max_column + 1):
            raw = sheet.cell(3, col).value
            if raw is None:
                break
            match = re.match(r"^(20\d{2})", str(raw).strip())
            require(match is not None, f"Cuadro 1, {get_column_letter(col)}3: año inválido {raw!r}")
            year = int(match.group(1))
            if col == 24:  # X3: segunda columna rotulada 2021.
                require(year == 2021 and sheet.cell(3, 23).value == "2021(d)"
                        and str(sheet.cell(3, 25).value).startswith("2023")
                        and sheet.cell(4, 24).value == 2_880_910,
                        "Cuadro 1: no se confirma la corrección documentada de X3 a 2022")
                self.change("1", "X3", "anio", str(raw), "2022",
                            "Entre 2021 y 2023; total 2.880.910 confirmado en metodología, tabla 10")
                year = 2022
            years.append((col, year))
        require([year for _, year in years] == list(range(2000, 2026)),
                f"Cuadro 1: secuencia de años inesperada: {[year for _, year in years]}")
        require(plain(sheet.cell(start, 1).value) == "total", "Cuadro 1: falta fila Total")
        national = {}
        for col, year in years:
            value = integer(sheet.cell(start, col).value, "1", f"{get_column_letter(col)}{start}")
            national[year] = value
            self.add_control("1", "nacional", value, anio=year)
        province_rows = []
        for row in self.body_rows(sheet, start + 1):
            province = self.label(sheet.cell(row, 1).value, "1", f"A{row}", "provincia")
            province_rows.append(province)
            for col, year in years:
                value = sheet.cell(row, col).value
                if value is None:
                    continue  # Faltante conservado como ausencia, nunca convertido en cero.
                count = integer(value, "1", f"{get_column_letter(col)}{row}")
                self.data["serie"].append(dict(anio=year, provincia=province,
                                               vehiculos=count, _source=f"1!{get_column_letter(col)}{row}"))
        self.raw["1"] = dict(national=national, provinces=province_rows)
        self.collect_notes("1")

    def matrix(self, number: str, row_dimension: str, output: str | None = None) -> None:
        first = "Provincia" if row_dimension == "provincia" else "Clase"
        sheet, start = self.sheet(number, first, "Total")
        require(plain(sheet.cell(2, 3).value) in ("servicio", "clase"),
                f"Cuadro {number}: dimensión de columnas inesperada")
        columns = []
        for col in range(3, sheet.max_column + 1):
            heading = sheet.cell(3, col).value
            if heading is None:
                break
            field = "clase" if number == "7" else "servicio"
            columns.append((col, self.label(heading, number, f"{get_column_letter(col)}3", field)))
        require(len(columns) == (11 if number == "7" else 4),
                f"Cuadro {number}: número inesperado de columnas de desglose")
        if number != "7":
            require(tuple(name for _, name in columns) == SERVICES,
                    f"Cuadro {number}: servicios inesperados")
        require(plain(sheet.cell(start, 1).value) == "total nacional",
                f"Cuadro {number}: falta total nacional")
        national = integer(sheet.cell(start, 2).value, number, f"B{start}")
        self.add_control(number, "nacional", national, anio=2025)
        national_columns = {}
        for col, name in columns:
            value = integer(sheet.cell(start, col).value, number, f"{get_column_letter(col)}{start}")
            national_columns[name] = value
            self.add_control(number, "nacional_desglose", value, anio=2025, **{"clase" if number == "7" else "servicio": name})
        marginal = {}
        detail = []
        for row in self.body_rows(sheet, start + 1):
            key = self.label(sheet.cell(row, 1).value, number, f"A{row}", row_dimension)
            marginal[key] = integer(sheet.cell(row, 2).value, number, f"B{row}")
            self.add_control(number, "marginal", marginal[key], anio=2025, **{row_dimension: key})
            for col, name in columns:
                count = integer(sheet.cell(row, col).value, number, f"{get_column_letter(col)}{row}")
                item = {row_dimension: key, "clase" if number == "7" else "servicio": name,
                        "vehiculos": count, "_source": f"{number}!{get_column_letter(col)}{row}"}
                detail.append(item)
                if output:
                    self.data[output].append(item)
        self.raw[number] = dict(national=national, national_columns=national_columns,
                                marginal=marginal, detail=detail)
        self.collect_notes(number)

    def fuel_service(self, number: str, dimension: str, output: str) -> None:
        first = "Provincia" if dimension == "provincia" else "Clase"
        sheet, start = self.sheet(number, first, "Tipo de Combustible")
        require(plain(sheet.cell(2, 3).value) == "total"
                and plain(sheet.cell(2, 4).value) == "servicio",
                f"Cuadro {number}: encabezados C2:D2 inesperados")
        services = [self.label(sheet.cell(3, col).value, number,
                               f"{get_column_letter(col)}3", "servicio") for col in range(4, 8)]
        require(tuple(services) == SERVICES, f"Cuadro {number}: servicios inesperados")
        national_fuels = {}
        national_service = defaultdict(int)
        detail = []
        marginal = {}
        for row in self.body_rows(sheet, start):
            raw_key = self.label(sheet.cell(row, 1).value, number, f"A{row}", dimension)
            fuel = self.label(sheet.cell(row, 2).value, number, f"B{row}", "combustible")
            total = integer(sheet.cell(row, 3).value, number, f"C{row}")
            service_values = {}
            for col, service in zip(range(4, 8), services):
                value = integer(sheet.cell(row, col).value, number, f"{get_column_letter(col)}{row}")
                service_values[service] = value
            self.check(f"cuadro {number}, fila {row}, servicios", sum(service_values.values()),
                       total, [{"_source": f"{number}!C{row}:G{row}", **service_values}])
            if plain(raw_key) == "total nacional":
                require(fuel not in national_fuels,
                        f"Cuadro {number}: combustible nacional repetido: {fuel}")
                national_fuels[fuel] = total
                self.add_control(number, "nacional_combustible", total, anio=2025, combustible=fuel)
                for service, value in service_values.items():
                    national_service[service] += value
                    self.add_control(number, "nacional_combustible_servicio", value,
                                     anio=2025, combustible=fuel, servicio=service)
            else:
                marginal[(raw_key, fuel)] = total
                self.add_control(number, "marginal", total, anio=2025,
                                 combustible=fuel, **{dimension: raw_key})
                for service, value in service_values.items():
                    item = {dimension: raw_key, "combustible": fuel, "servicio": service,
                            "vehiculos": value, "_source": f"{number}!{get_column_letter(services.index(service)+4)}{row}"}
                    detail.append(item)
                    self.data[output].append(item)
        require(len(national_fuels) == 6, f"Cuadro {number}: se esperaban seis combustibles nacionales")
        self.raw[number] = dict(national=sum(national_fuels.values()),
                                national_fuels=national_fuels,
                                national_service=dict(national_service),
                                marginal=marginal, detail=detail)
        self.collect_notes(number)

    def rates(self) -> None:
        sheet, start = self.sheet("18", "Provincia de matriculación vehicular",
                                  "Número de vehículos matriculados")
        require("poblacion" in plain(sheet.cell(2, 3).value)
                and "1.000" in str(sheet.cell(2, 4).value),
                "Cuadro 18: encabezados de población o tasa inesperados")
        require(plain(sheet.cell(start, 1).value) == "total nacional",
                "Cuadro 18: falta total nacional")
        national = (integer(sheet.cell(start, 2).value, "18", "B3"),
                    integer(sheet.cell(start, 3).value, "18", "C3"),
                    float(sheet.cell(start, 4).value))
        self.add_control("18", "nacional", national[0], anio=2025,
                         poblacion=national[1], tasa_por_1000=national[2])
        for row in self.body_rows(sheet, start + 1):
            province = self.label(sheet.cell(row, 1).value, "18", f"A{row}", "provincia")
            vehicles = integer(sheet.cell(row, 2).value, "18", f"B{row}")
            population = integer(sheet.cell(row, 3).value, "18", f"C{row}")
            rate = float(sheet.cell(row, 4).value)
            self.data["tasas"].append(dict(provincia=province, vehiculos=vehicles,
                                           poblacion=population, tasa_por_1000=rate,
                                           _source=f"18!A{row}:D{row}"))
        self.raw["18"] = dict(national=national)
        self.collect_notes("18")

    def check(self, name: str, actual: int | float, expected: int | float,
              rows: list[dict], tolerance: float = 0) -> None:
        difference = actual - expected
        if abs(difference) <= tolerance:
            self.passed.append(name)
            return
        contributors = "; ".join(str(row) for row in rows)
        self.errors.append(f"{name}: esperado={expected}, obtenido={actual}, "
                           f"diferencia={difference}; filas contribuyentes: {contributors}")

    def check_group(self, name: str, rows: list[dict], keys: tuple[str, ...],
                    expected: dict, field: str = "vehiculos") -> None:
        groups: dict[object, list[dict]] = defaultdict(list)
        for row in rows:
            key = tuple(row[k] for k in keys)
            groups[key[0] if len(key) == 1 else key].append(row)
        for key in sorted(set(groups) | set(expected), key=str):
            contributors = groups.get(key, [])
            self.check(f"{name} [{key}]", sum(r[field] for r in contributors),
                       expected.get(key, 0), contributors)

    def validate(self) -> None:
        notes_1 = [plain(note["texto"]) for note in self.notes if note["cuadro"] == "1"]
        notes_16 = [plain(note["texto"]) for note in self.notes if note["cuadro"] == "16"]
        notes_18 = [plain(note["texto"]) for note in self.notes if note["cuadro"] == "18"]
        require(any("residencia del propietario" in text for text in notes_1)
                and any("provisionales" in text and "2025" in text for text in notes_1)
                and any("2022 y anteriores" in text for text in notes_1),
                "Cuadro 1: faltan notas de territorio o estado de las cifras")
        require(any("otros combustibles" in text for text in notes_16),
                "Cuadro 16: falta nota sobre otros combustibles")
        require(any("proyecciones de poblacion" in text for text in notes_18),
                "Cuadro 18: falta nota sobre la fuente poblacional")
        self.passed.append("notas de territorio, revisión, combustible y población detectadas")
        # Integridad estructural de cada salida; no se imputan filas faltantes.
        for name, (_, columns) in OUTPUTS.items():
            rows = self.data[name]
            keys = tuple(column for column in columns
                         if column not in ("vehiculos", "poblacion", "tasa_por_1000"))
            seen = {}
            for row in rows:
                key = tuple(row[column] for column in keys)
                if key in seen:
                    self.errors.append(f"{name}: clave duplicada {key}; filas "
                                       f"{seen[key]['_source']} y {row['_source']}")
                seen[key] = row
                if row["vehiculos"] < 0:
                    self.errors.append(f"{name}: conteo negativo en {row['_source']}: {row}")
                if name == "serie" and not 2000 <= row["anio"] <= 2025:
                    self.errors.append(f"{name}: año fuera de rango en {row['_source']}: {row}")
                if name == "tasas" and row["poblacion"] <= 0:
                    self.errors.append(f"{name}: población no positiva en {row['_source']}: {row}")
            self.passed.append(f"{name}: claves únicas, conteos no negativos y rango de años")

        series = self.data["serie"]
        province_2025 = [row for row in series if row["anio"] == 2025]
        require(len(set(row["provincia"] for row in province_2025)) == 24,
                "Cuadro 1: se esperaban 24 provincias en 2025")
        for year, total in self.raw["1"]["national"].items():
            group = [row for row in series if row["anio"] == year]
            self.check(f"cuadro 1, provincias {year}", sum(r["vehiculos"] for r in group), total, group)
        self.check("cuadro 1, total nacional 2024", self.raw["1"]["national"][2024],
                   EXPECTED_2024, [{"_source": "1!Z4", "vehiculos": self.raw["1"]["national"][2024]}])
        self.check("cuadro 1, total nacional 2025", self.raw["1"]["national"][2025],
                   EXPECTED_2025, [{"_source": "1!AA4", "vehiculos": self.raw["1"]["national"][2025]}])
        self.check("diferencia 2025-2024", self.raw["1"]["national"][2025]
                   - self.raw["1"]["national"][2024], 174_828,
                   [{"_source": "1!Z4", "vehiculos": self.raw["1"]["national"][2024]},
                    {"_source": "1!AA4", "vehiculos": self.raw["1"]["national"][2025]}])

        for number in ("2", "4", "7", "16", "17"):
            source = self.raw[number]
            if number in ("2", "7", "16"):
                self.check(f"cuadro {number}, 24 provincias",
                           len({r["provincia"] for r in source["detail"]}), 24,
                           source["detail"])
            if number in ("2", "4"):
                keys = (("provincia", "servicio") if number == "2"
                        else ("clase", "servicio"))
                seen = {}
                for row in source["detail"]:
                    key = tuple(row[k] for k in keys)
                    if key in seen:
                        self.errors.append(f"cuadro {number}: clave duplicada {key}; "
                                           f"filas {seen[key]} y {row['_source']}")
                    seen[key] = row["_source"]
                    if row["vehiculos"] < 0:
                        self.errors.append(f"cuadro {number}: conteo negativo: {row}")
            national_rows = ([{"_source": f"{number}!B4", "vehiculos": source["national"]}]
                             if number in ("2", "4", "7") else
                             [{"_source": f"{number}!C4:C9", "combustibles": source["national_fuels"]}])
            self.check(f"cuadro {number}, nacional", source["national"],
                       EXPECTED_2025, national_rows)
            self.check(f"cuadro {number}, detalle sin marginales",
                       sum(r["vehiculos"] for r in source["detail"]),
                       source["national"], source["detail"])
            if number in ("2", "4", "7"):
                self.check_group(f"cuadro {number}, marginal por fila", source["detail"],
                                 ("provincia",) if number in ("2", "7") else ("clase",),
                                 source["marginal"])
                self.check_group(f"cuadro {number}, marginal por columna", source["detail"],
                                 ("clase",) if number == "7" else ("servicio",),
                                 source["national_columns"])
            else:
                self.check_group(f"cuadro {number}, provincia/clase por combustible",
                                 source["detail"],
                                 (("provincia", "combustible") if number == "16"
                                  else ("clase", "combustible")), source["marginal"])
                self.check_group(f"cuadro {number}, combustible", source["detail"],
                                 ("combustible",), source["national_fuels"])
                self.check_group(f"cuadro {number}, servicio", source["detail"],
                                 ("servicio",), source["national_service"])

        # Los cuadros 2 y 4 se usan solo como controles de las matrices más ricas.
        self.check_group("cuadros 2/16, provincia-servicio", self.raw["16"]["detail"],
                         ("provincia", "servicio"),
                         {(r["provincia"], r["servicio"]): r["vehiculos"]
                          for r in self.raw["2"]["detail"]})
        self.check_group("cuadros 4/17, clase-servicio", self.raw["17"]["detail"],
                         ("clase", "servicio"),
                         {(r["clase"], r["servicio"]): r["vehiculos"]
                          for r in self.raw["4"]["detail"]})
        self.check_group("cuadros 1/7, provincias 2025", self.raw["7"]["detail"],
                         ("provincia",),
                         {r["provincia"]: r["vehiculos"] for r in province_2025})
        self.check_group("cuadros 7/17, clases 2025", self.raw["17"]["detail"],
                         ("clase",), self.raw["7"]["national_columns"])
        self.check("cuadros 16/17, combustible nacional",
                   self.raw["16"]["national_fuels"] == self.raw["17"]["national_fuels"],
                   True, [{"_source": "16!C4:C9", "combustibles": self.raw["16"]["national_fuels"]},
                          {"_source": "17!C4:C9", "combustibles": self.raw["17"]["national_fuels"]}])

        rates = self.data["tasas"]
        self.check("cuadro 18, 24 provincias", len(rates), 24, rates)
        self.check("cuadro 18, vehículos provinciales", sum(r["vehiculos"] for r in rates),
                   EXPECTED_2025, rates)
        self.check("cuadro 18, población provincial", sum(r["poblacion"] for r in rates),
                   EXPECTED_POPULATION, rates)
        national_vehicles, national_population, national_rate = self.raw["18"]["national"]
        self.check("cuadro 18, vehículos nacionales oficiales", national_vehicles,
                   EXPECTED_2025, [{"_source": "18!B3", "vehiculos": national_vehicles}])
        self.check("cuadro 18, población nacional oficial", national_population,
                   EXPECTED_POPULATION, [{"_source": "18!C3", "poblacion": national_population}])
        self.check("cuadro 18, tasa nacional oficial", national_vehicles / national_population * 1000,
                   national_rate, [{"_source": "18!B3:D3", "vehiculos": national_vehicles,
                                    "poblacion": national_population, "tasa_por_1000": national_rate}],
                   tolerance=1e-9)
        self.check("cuadro 18, tasa nacional aproximada", national_vehicles / national_population * 1000,
                   183.0232, [{"_source": "18!B3:D3", "vehiculos": national_vehicles,
                               "poblacion": national_population, "tasa_por_1000": national_rate}],
                   tolerance=0.00005)
        for row in rates:
            self.check(f"cuadro 18, tasa {row['provincia']}",
                       row["vehiculos"] / row["poblacion"] * 1000,
                       row["tasa_por_1000"], [row], tolerance=1e-9)
        self.check_group("cuadros 1/18, provincias 2025", rates, ("provincia",),
                         {r["provincia"]: r["vehiculos"] for r in province_2025})

        if self.errors:
            raise DataError("Fallaron las validaciones:\n- " + "\n- ".join(self.errors))

    @staticmethod
    def write_csv(path: Path, fields: tuple[str, ...], rows: list[dict]) -> None:
        with path.open("w", newline="", encoding="utf-8") as target:
            writer = csv.DictWriter(target, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow(row)

    def publish(self, source: Path, source_hash: str) -> None:
        require(hash_file(source) == source_hash, "El archivo original cambió durante la preparación")
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        for name, (filename, fields) in OUTPUTS.items():
            self.write_csv(OUTPUT_DIR / filename, fields, self.data[name])
        self.write_csv(OUTPUT_DIR / "totales_oficiales.csv", CONTROL_FIELDS, self.controls)
        self.write_csv(OUTPUT_DIR / "cambios_etiquetas.csv", CHANGE_FIELDS, self.changes)
        self.write_csv(OUTPUT_DIR / "notas_fuente.csv", NOTE_FIELDS, self.notes)
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        output_lines = "\n".join(
            f"- `data/procesada/{filename}`: {len(self.data[name])} filas; columnas "
            f"`{', '.join(fields)}`."
            for name, (filename, fields) in OUTPUTS.items()
        )
        checks = (
            f"- **{len(self.passed)} controles correctos**, sin claves duplicadas, "
            "conteos negativos ni años fuera de 2000-2025.\n"
            "- Cuadro 1: cada año concilia con el total nacional; los totales de "
            "2024 y 2025 y su diferencia coinciden con los controles solicitados.\n"
            "- Cuadros 2, 4 y 7: nacionales, marginales por fila y por columna "
            "concilian; 2 y 4 coinciden además con los cruces de servicio de 16 y 17.\n"
            "- Cuadros 16 y 17: cada fila concilia con sus servicios; los totales "
            "por combustible, servicio, provincia o clase suman 3.313.390 sin marginales.\n"
            "- Cuadro 18: 24 provincias, 18.103.660 habitantes y todas las tasas "
            "provinciales y nacional conciliadas con la fórmula."
        )
        REPORT.write_text(
            "# Preprocesamiento de vehículos matriculados ESTRA 2025\n\n"
            "## Entradas\n\n"
            f"- Libro: `data/original/2025_ESTRA_TABULADOS_EXCEL/{source.name}`. "
            f"SHA-256: `{source_hash}`.\n"
            "- Hojas leídas: `1`, `2`, `4`, `7`, `16`, `17`, `18`. "
            "Los cuadros 2 y 4 se utilizan solo para validar los cruces de servicio.\n"
            "- Criterios metodológicos: `informe/diagnostico_datos.md`; "
            "referencias del INEC citadas allí.\n\n"
            "## Reglas\n\n"
            "- Se detectan encabezados en filas 2-3 y datos hasta la primera fila vacía después "
            "del bloque. Los totales nacionales y marginales se extraen a `totales_oficiales.csv` "
            "y nunca se suman junto con el detalle.\n"
            "- El cuadro 1 se pasa a provincia × año. `X3`, segunda etiqueta `2021(d)`, "
            "se interpreta como 2022 solo en la salida: está entre 2021 y 2023 y su "
            "total 2.880.910 coincide con la tabla 10 de la metodología.\n"
            "- `Suv` se normaliza a `SUV` y `Otros1` a `Otros` (el 1 indica una nota); "
            "cada cambio de etiqueta se registra con celda "
            "de origen en `cambios_etiquetas.csv`. No se rellenan celdas vacías ni combinaciones "
            "ausentes; los ceros explícitos se conservan.\n"
            "- Las tasas se conservan como valores oficiales; se recalculan por separado "
            "para validar numerador, denominador y precisión.\n\n"
            "## Salidas\n\n"
            f"{output_lines}\n"
            f"- `data/procesada/totales_oficiales.csv`: {len(self.controls)} filas de control, "
            "separadas de las tablas analíticas.\n"
            f"- `data/procesada/cambios_etiquetas.csv`: {len(self.changes)} cambios auditables.\n"
            f"- `data/procesada/notas_fuente.csv`: {len(self.notes)} notas y atribuciones "
            "detectadas en las hojas originales.\n\n"
            "## Resultados de validación\n\n"
            f"- Nacional 2024: **{format(EXPECTED_2024, ',').replace(',', '.')}**; "
            f"2025: **{format(EXPECTED_2025, ',').replace(',', '.')}**; "
            "diferencia: **174.828** vehículos.\n"
            f"- Población 2025: **{format(EXPECTED_POPULATION, ',').replace(',', '.')}**; "
            f"tasa nacional: **{f'{EXPECTED_2025 / EXPECTED_POPULATION * 1000:.6f}'.replace('.', ',')}** por 1.000.\n"
            "- Todas las comprobaciones siguientes finalizaron sin diferencias. "
            "Si alguna falla, el proceso se detiene y muestra cuadro, diferencia y filas "
            "contribuyentes.\n\n"
            f"{checks}\n\n"
            "## Limitaciones\n\n"
            "- Los datos de 2025 son provisionales; 2023-2024, semidefinitivos. "
            "Los ceros históricos explícitos y las combinaciones ausentes se preservan, "
            "sin inferir valores.\n"
            "- No existe cruce provincia × clase × combustible ni una serie histórica "
            "de tasas con los archivos disponibles. La población del cuadro 18 "
            "corresponde solamente a 2025.\n"
            "- La definición territorial debe leerse con la advertencia del diagnóstico: "
            "el diccionario y el cuadro 1 hablan de residencia del propietario, mientras "
            "el encabezado del cuadro 18 usa otra expresión.\n",
            encoding="utf-8",
        )
        require(hash_file(source) == source_hash, "El archivo original cambió durante la publicación")


def main() -> None:
    source = find_source()
    source_hash = hash_file(source)
    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        preparation = Preparation(workbook)
        preparation.series()
        preparation.matrix("2", "provincia")
        preparation.matrix("4", "clase")
        preparation.matrix("7", "provincia", "clase")
        preparation.fuel_service("16", "provincia", "prov_comb")
        preparation.fuel_service("17", "clase", "class_comb")
        preparation.rates()
        preparation.validate()
        preparation.publish(source, source_hash)
        print("Preparación completada; todas las validaciones pasaron.")
        for name, (filename, _) in OUTPUTS.items():
            print(f"  {filename}: {len(preparation.data[name])} filas")
        print(f"  totales_oficiales.csv: {len(preparation.controls)} filas")
        print(f"  cambios_etiquetas.csv: {len(preparation.changes)} cambios")
        print(f"  notas_fuente.csv: {len(preparation.notes)} notas")
        print(f"  informe/preprocesamiento.md: {len(preparation.passed)} controles OK")
    finally:
        workbook.close()


if __name__ == "__main__":
    try:
        main()
    except DataError as error:
        raise SystemExit(str(error)) from error
