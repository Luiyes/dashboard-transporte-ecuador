# Preprocesamiento de vehículos matriculados ESTRA 2025

## Entradas

- Libro: `data/original/2025_ESTRA_TABULADOS_EXCEL/1.2025_TABULADOS_VEHÍCULOS_MATRICULADOS_ESTRA_ANUAL.xlsx`. SHA-256: `1d2a3ca40df9759e1d9f4f5525fc2704e394ec4a2778290ee9400366f48b172b`.
- Hojas leídas: `1`, `2`, `4`, `7`, `16`, `17`, `18`. Los cuadros 2 y 4 se utilizan solo para validar los cruces de servicio.
- Criterios metodológicos: `informe/diagnostico_datos.md`; referencias del INEC citadas allí.

## Reglas

- Se detectan encabezados en filas 2-3 y datos hasta la primera fila vacía después del bloque. Los totales nacionales y marginales se extraen a `totales_oficiales.csv` y nunca se suman junto con el detalle.
- El cuadro 1 se pasa a provincia × año. `X3`, segunda etiqueta `2021(d)`, se interpreta como 2022 solo en la salida: está entre 2021 y 2023 y su total 2.880.910 coincide con la tabla 10 de la metodología.
- `Suv` se normaliza a `SUV` y `Otros1` a `Otros` (el 1 indica una nota); cada cambio de etiqueta se registra con celda de origen en `cambios_etiquetas.csv`. No se rellenan celdas vacías ni combinaciones ausentes; los ceros explícitos se conservan.
- Las tasas se conservan como valores oficiales; se recalculan por separado para validar numerador, denominador y precisión.

## Salidas

- `data/procesada/serie_provincial.csv`: 624 filas; columnas `anio, provincia, vehiculos`.
- `data/procesada/clase_por_provincia_2025.csv`: 264 filas; columnas `provincia, clase, vehiculos`.
- `data/procesada/combustible_servicio_por_provincia_2025.csv`: 508 filas; columnas `provincia, combustible, servicio, vehiculos`.
- `data/procesada/combustible_servicio_por_clase_2025.csv`: 208 filas; columnas `clase, combustible, servicio, vehiculos`.
- `data/procesada/tasa_provincial_2025.csv`: 24 filas; columnas `provincia, vehiculos, poblacion, tasa_por_1000`.
- `data/procesada/totales_oficiales.csv`: 347 filas de control, separadas de las tablas analíticas.
- `data/procesada/cambios_etiquetas.csv`: 12 cambios auditables.
- `data/procesada/notas_fuente.csv`: 35 notas y atribuciones detectadas en las hojas originales.

## Resultados de validación

- Nacional 2024: **3.138.562**; 2025: **3.313.390**; diferencia: **174.828** vehículos.
- Población 2025: **18.103.660**; tasa nacional: **183,023212** por 1.000.
- Todas las comprobaciones siguientes finalizaron sin diferencias. Si alguna falla, el proceso se detiene y muestra cuadro, diferencia y filas contribuyentes.

- **747 controles correctos**, sin claves duplicadas, conteos negativos ni años fuera de 2000-2025.
- Cuadro 1: cada año concilia con el total nacional; los totales de 2024 y 2025 y su diferencia coinciden con los controles solicitados.
- Cuadros 2, 4 y 7: nacionales, marginales por fila y por columna concilian; 2 y 4 coinciden además con los cruces de servicio de 16 y 17.
- Cuadros 16 y 17: cada fila concilia con sus servicios; los totales por combustible, servicio, provincia o clase suman 3.313.390 sin marginales.
- Cuadro 18: 24 provincias, 18.103.660 habitantes y todas las tasas provinciales y nacional conciliadas con la fórmula.

## Limitaciones

- Los datos de 2025 son provisionales; 2023-2024, semidefinitivos. Los ceros históricos explícitos y las combinaciones ausentes se preservan, sin inferir valores.
- No existe cruce provincia × clase × combustible ni una serie histórica de tasas con los archivos disponibles. La población del cuadro 18 corresponde solamente a 2025.
- La definición territorial debe leerse con la advertencia del diagnóstico: el diccionario y el cuadro 1 hablan de residencia del propietario, mientras el encabezado del cuadro 18 usa otra expresión.
