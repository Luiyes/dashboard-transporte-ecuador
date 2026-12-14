# Diagnóstico de datos: vehículos matriculados, ESTRA 2025

## Alcance del inventario

Se inspeccionaron, en lectura, los archivos de `data/original/` y `referencias/`. Los dos ZIP de `data/original/` contienen las mismas familias de archivos que ya están descomprimidas: cinco libros de tabulados y cinco diccionarios. Para este proyecto, la fuente cuantitativa pertinente es `data/original/2025_ESTRA_TABULADOS_EXCEL/1.2025_TABULADOS_VEHÍCULOS_MATRICULADOS_ESTRA_ANUAL.xlsx` (hojas `ÍNDICE` y `1` a `18`). El diccionario pertinente es `data/original/2025_ESTRA_diccionario_de_variables_v2/2025_ESTRA_Diccionario_variables_VM.xlsx` (hoja `Diccionario`). Los libros aéreo, marítimo, de siniestros y ferroviario, junto con sus cuatro diccionarios, tratan otras unidades de análisis y quedan fuera del alcance.

Se revisaron también `referencias/2025_METODOLOGIA_ESTRA.pdf` (ficha técnica, indicador, cuadros y estado de cifras; pp. 7-8, 40, 42, 44-45 y 70-71) y `referencias/2025_ESTRA_GUIA_DE_USUARIO.pdf` (unidad de observación, cobertura y variables; pp. 5-8). La guía menciona una base de microdatos de 3.313.390 registros, pero **esa base no está en `data/original/`**. El diccionario describe variables, no aporta registros para crear cruces adicionales. El diagnóstico se limita a los tabulados disponibles.

La unidad estadística subyacente es el **vehículo motorizado matriculado**; cada celda de los cuadros cuenta vehículos, salvo la población y la tasa del cuadro 18. La fuente primaria de los conteos es la Agencia Nacional de Tránsito (ANT), procesada por INEC. El diccionario define provincia y cantón como residencia del propietario; la nota del cuadro 1 confirma esa definición. El encabezado del cuadro 18 dice “provincia de matriculación vehicular”, una etiqueta distinta. Para interpretar y rotular las vistas provinciales se debe advertir esta discrepancia documental y usar con cautela “provincia asociada al vehículo en el tabulado”; no presentarla como lugar donde circula el vehículo.

## Cuadros utilizables

Todos los cuadros siguientes pertenecen al libro de vehículos indicado arriba. “Total” significa vehículos matriculados, salvo donde se indica otro denominador. Las hojas usan el mismo número que el cuadro.

| Cuadro / hoja | Unidad de análisis de la tabla y dimensiones disponibles | Período | Total y verificación | Limitaciones para la visualización |
|---|---|---|---|---|
| **1 — serie histórica por provincia** | Una celda por **provincia × año**; 24 provincias y total nacional. | 2000-2025, anual (26 columnas). | 2024: **3.138.562**; 2025: **3.313.390**. La suma provincial coincide con el total en ambos años. | Solo hay año y provincia: no permite clase, combustible ni servicio históricos. La columna **X** está rotulada otra vez `2021(d)`, pero su posición entre 2021 y 2023, el valor nacional **2.880.910** y la metodología (p. 44) indican **2022**; corregir el nombre únicamente en la preparación de datos, registrando el error del origen. Los valores de 2023 fueron actualizados; hay advertencias de armonización en 2016, cambio territorial en 2017 y condiciones de registro en 2019. Los ceros en provincias que aún no existían o no se reportaban deben contextualizarse, no leerse automáticamente como ausencia real de vehículos. |
| **2 — servicio por provincia** | **Provincia × servicio** (`Particular`, `Alquiler`, `Estado`, `Otros`), con marginal provincial. | 2025. | **3.313.390**; particulares 3.071.182, alquiler 212.915, Estado 28.095 y otros 1.198. | Sirve para filtrar servicio dentro de provincia, pero no añade clase ni combustible al mismo cruce. `Otros` agrupa servicio diplomático, organismos internacionales y agrícolas. |
| **4 — clase por servicio** | **Clase × servicio**, con marginal por clase. | 2025. | **3.313.390**. | Permite composición nacional por clase y servicio, no provincia ni combustible simultáneos. |
| **7 — clase por provincia** | **Provincia × clase**; 24 provincias y 11 clases (automóvil, autobús, camión, camioneta, furgoneta, SUV, motocicleta, tanquero, tráiler, volqueta y otra clase). | 2025. | **3.313.390**; las 24 filas provinciales suman el total y cada columna de clase concilia con su marginal nacional. | Es el cuadro principal para composición por clase en provincias. No contiene combustible ni servicio. La grafía `SUV` / `Suv` cambia entre cuadros y debe normalizarse solo como etiqueta. |
| **16 — combustible por provincia y servicio** | Una fila por **provincia × tipo de combustible**, con columnas de servicio: `Particular`, `Alquiler`, `Estado`, `Otros`; incluye seis filas de total nacional por combustible. | 2025. | La suma de las seis filas nacionales es **3.313.390**; también coincide la suma de todas las filas provinciales. | Permite combinar **provincia + combustible + servicio**. No contiene clase. Algunas combinaciones sin vehículos no aparecen como fila; no confundir fila ausente con dato desconocido al preparar una matriz completa. `Otro` combustible (171) significa tipo no registrado, distinto de `Otros` servicio. |
| **17 — combustible por clase y servicio** | Una fila por **clase × tipo de combustible**, con columnas de servicio y seis filas nacionales por combustible. | 2025. | La suma de las seis filas nacionales es **3.313.390** y la de las clases también. | Permite combinar **clase + combustible + servicio** a nivel nacional, pero no provincia. También omite algunas combinaciones de valor cero. |
| **18 — vehículos por 1.000 habitantes** | Una fila por **provincia** (más total nacional): vehículos, **población proyectada 2025** y tasa = vehículos / población × 1.000. | 2025 únicamente. | **3.313.390** vehículos / **18.103.660** habitantes = **183,0232** vehículos por 1.000 habitantes a nivel nacional. La suma de poblaciones provinciales y el recálculo de las 25 tasas concilian. | No hay denominadores de otros años en los archivos, por lo que no procede una serie histórica de tasas. La tasa nacional debe calcularse con totales, no promediar tasas provinciales. No es porcentaje de personas propietarias ni medida de circulación vial. |

La composición nacional de **clases** del cuadro 7 está encabezada por motocicletas (1.027.569; 31,01 %), automóviles (831.342; 25,09 %) y SUV (661.733; 19,97 %). La de **combustibles** de los cuadros 16 y 17 coincide: gasolina 2.793.794 (84,32 %), diésel 452.342 (13,65 %), híbrido 55.826 (1,68 %), eléctrico 11.141 (0,34 %), gas licuado de petróleo 116 y otro/no registrado 171. Estos porcentajes usan como denominador los 3.313.390 vehículos; los porcentajes filtrados deben recalcular su denominador dentro del cruce realmente publicado.

## Compatibilidad de filtros

La coincidencia de marginales **no** convierte los cuadros en una tabla de microdatos. Cada selección múltiple debe resolverse en **un cuadro que contenga todas las dimensiones solicitadas**:

| Selección conjunta | Cuadro que la respalda | Uso válido |
|---|---|---|
| Año + provincia | 1 | Conteo anual por provincia; para 2025 puede compararse el total provincial con otros cuadros. |
| Provincia + clase | 7 | Composición por clase dentro de una provincia en 2025. |
| Provincia + servicio | 2 o 16 | Composición por servicio dentro de una provincia en 2025. |
| Clase + servicio | 4 o 17 | Composición nacional por clase y servicio en 2025. |
| Provincia + combustible + servicio | 16 | Composición por combustible y servicio dentro de una provincia en 2025. |
| Clase + combustible + servicio | 17 | Composición por combustible y servicio dentro de una clase, a nivel nacional en 2025. |
| Provincia + tasa por 1.000 habitantes | 18 | Tasa total provincial en 2025. |

**No están publicados** los cruces provincia × clase × combustible, provincia × clase × servicio, provincia × clase × combustible × servicio, ni año × clase/combustible para la serie 2000-2025. Por ejemplo, seleccionar Pichincha, motocicleta y eléctrico **no** da un conteo observable: el cuadro 7 aporta Pichincha × motocicleta y el 17 aporta motocicleta × eléctrico, pero no su intersección. Tampoco corresponde aplicar un filtro global de combustible a la serie histórica o a la tasa publicada del cuadro 18. Puede calcularse un indicador derivado de 2025 para un subconjunto provincial usando población del cuadro 18, pero tendría que rotularse explícitamente como cálculo propio y respetar el cruce disponible; no es una tasa oficial del cuadro 18.

Para una interfaz, los filtros han de ser **locales a la vista** o activarse solo cuando el cuadro seleccionado contiene todas sus dimensiones. Si se ofrecen varios paneles a la vez, cada uno debe mostrar qué selecciones acepta; un filtro sin soporte no debe alterar silenciosamente otros paneles.

## Conciliación y cautelas metodológicas

- El total nacional de **2024 = 3.138.562** y el de **2025 = 3.313.390** coinciden exactamente con los valores de control solicitados y con la tabla 10 de la metodología (p. 44). La diferencia es **174.828 vehículos** (**+5,57 %** respecto de 2024).
- En 2025, las sumas de las 24 provincias (cuadros 1, 7, 16 y 18), las 11 clases (cuadros 7 y 17), los seis combustibles (cuadros 16 y 17) y los cuatro servicios (cuadros 2, 4, 16 y 17) concilian con **3.313.390**. El cuadro 18 concilia además población nacional y tasas con la fórmula publicada.
- Los **3.313.390** de 2025 son **provisionales**; 2023-2024 son **semidefinitivos** y 2022 y anteriores, **definitivos** (metodología, p. 45; notas del cuadro 1). Toda comparación reciente debe conservar ese estado de revisión.
- El cuadro 1 registra cambios metodológicos o administrativos que afectan la lectura longitudinal: armonización de 2016, actualización territorial de Esmeraldas y Santo Domingo de los Tsáchilas en 2017, efecto de bajas y renovaciones en 2019, y actualización de 2023. Se recomienda mostrar las notas junto a la serie y evitar atribuir cada variación únicamente a cambios del parque vehicular.
- Los conteos son de **vehículos matriculados en el período**, no ventas, viajes, emisiones ni vehículos circulando efectivamente. El año de modelo de otros cuadros es año de fabricación y no debe confundirse con el año de referencia estadística.

## Alcance definitivo propuesto

Desarrollar más adelante un dashboard descriptivo de **vehículos motorizados matriculados del Ecuador** con cuatro vistas delimitadas: **(1)** serie anual 2000-2025 por provincia y total nacional, **(2)** tasas totales por 1.000 habitantes por provincia en 2025, **(3)** composición por clase nacional y provincial en 2025, y **(4)** composición por combustible nacional y provincial en 2025, con servicio como desglose opcional solo donde los cuadros 16 y 17 lo permiten. Se pueden mostrar cruces clase × combustible × servicio **nacionales** en una vista específica. Mostrar fuente, estado de cifras, unidad, denominador y notas de comparabilidad en cada vista. Mantener los filtros locales y no generar cruces ausentes. Este informe no implementa el dashboard ni modifica archivos originales.
