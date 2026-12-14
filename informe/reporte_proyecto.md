# Vehículos matriculados en Ecuador: evolución y composición

**Informe técnico del proyecto — Fase 2**  
**Integrantes:** [Nombres completos de integrantes]  
**Asignatura:** Visualización de Datos  
**Fecha:** 12 de diciembre de 2026

## 1. Problema, relevancia y propuesta

Las estadísticas de vehículos matriculados del Ecuador están distribuidas en cuadros de Excel con distintas dimensiones, marginales y notas. Esto dificulta comparar la evolución temporal, la magnitud provincial, la tasa por habitante y la composición sin contar dos veces un total o combinar dimensiones que nunca se publicaron juntas. La diferencia entre cantidad y tasa importa para la planificación: una provincia puede ocupar posiciones distintas según el indicador.

El proyecto ofrece un dashboard descriptivo en Streamlit con cuatro secciones: Evolución, Territorio, Clases y Combustible. La aplicación muestra unidades, denominadores y notas de lectura junto a los gráficos, y mantiene los filtros dentro del cuadro que sustenta cada vista. Su finalidad es facilitar preguntas exploratorias y comparaciones verificables. No permite inferir ventas, circulación efectiva, demanda de infraestructura ni causas de los cambios observados.

## 2. Usuario, escenario e historias de uso

El usuario principal propuesto es **una persona analista de planificación provincial** que prepara una nota comparativa para una reunión técnica. El escenario es **hipotético**; no se realizaron entrevistas, pruebas con usuarios ni observación de campo. El público secundario incluye estudiantes y docentes que necesitan leer estadísticas públicas con cautela. Se usan historias de usuario como recurso de diseño, no como evidencia empírica de necesidades reales.

1. **Como analista de planificación provincial, quiero** comparar el total de mi provincia con el total nacional entre 2000 y 2025 **para** situar su trayectoria y advertir los cambios de revisión de la serie.
2. **Como analista de planificación provincial, quiero** ordenar provincias por número de vehículos y por tasa por 1.000 habitantes **para** distinguir escala absoluta de intensidad relativa respecto de la población.
3. **Como analista de planificación provincial, quiero** comparar dos provincias clase por clase **para** identificar diferencias descriptivas en la composición de los vehículos matriculados.
4. **Como analista de planificación provincial, quiero** consultar combustible y servicio de una provincia y luego explorar una clase a escala nacional **para** aprovechar ambos cruces publicados sin atribuir a la provincia el desglose nacional por clase.

**Recorrido de uso.** La persona abre Evolución, fija el intervalo 2000–2025, agrega hasta tres provincias y lee el total nacional y las notas de comparabilidad. Pasa a Territorio, observa la tasa inicial en el mapa, selecciona una provincia en el polígono o el selector, consulta su ficha y posición en el ranking, y cambia el indicador a vehículos. Puede encuadrar el continente o Galápagos y ampliar el ranking a 24. En Clases observa la composición nacional, cambia a su provincia y después compara dos provincias. En Combustible selecciona la provincia y, si lo necesita, servicio y combustible; al pasar al modo «Nacional por clase», consulta una clase sin conservar un filtro provincial incompatible. «Todas» o «Todos» restablecen cada selección local.

## 3. Fuente, cobertura y estado de las cifras

La fuente pública de los **datos ESTRA 2025** es el INEC: [página de Transporte](https://www.ecuadorencifras.gob.ec/transporte/) y [ZIP oficial de tabulados Excel](https://www.ecuadorencifras.gob.ec/documentos/web-inec/Estadisticas_Economicas/Estadistica%20de%20Transporte/ESTRA/2025/2025_ESTRA_TABULADOS_EXCEL.zip). El enlace directo del ZIP se comprobó con una solicitud `HEAD`: HTTP 200, tipo `application/zip`, longitud 14.802.955 bytes, igual al tamaño del ZIP local. El archivo de trabajo es `1.2025_TABULADOS_VEHÍCULOS_MATRICULADOS_ESTRA_ANUAL.xlsx`, alojado en `data/original/2025_ESTRA_TABULADOS_EXCEL/`. Se consultaron también la [Metodología ESTRA, **actualizada en julio de 2026**](https://www.ecuadorencifras.gob.ec/documentos/web-inec/Estadisticas_Economicas/Estadistica%20de%20Transporte/ESTRA/2025/2025_METODOLOGIA_ESTRA.pdf) y la [Guía de usuario ESTRA 2025](https://www.ecuadorencifras.gob.ec/documentos/web-inec/Estadisticas_Economicas/Estadistica%20de%20Transporte/ESTRA/2025/2025_ESTRA_GUIA_DE_USUARIO.pdf). La fecha de actualización del documento metodológico no cambia el período de referencia de los tabulados. La institución productora es el INEC y la fuente primaria de los registros vehiculares es la ANT.

La cobertura es nacional y provincial: 24 provincias. La serie anual comprende **2000–2025**; las desagregaciones por clase, combustible, servicio y la población proyectada corresponden a **2025**. La unidad estadística subyacente es el **vehículo motorizado matriculado**. La población en el cuadro 18 es un denominador agregado para la tasa. Según las notas del INEC, **2025 es provisional; 2023–2024 son semidefinitivos; 2022 y anteriores son definitivos**. El diagnóstico de fuentes y cuadros está en [diagnostico_datos.md](diagnostico_datos.md).

## 4. Abstracción de datos

El vehículo individual es la entidad subyacente, pero el proyecto **no dispone de microdatos individuales**. Cada fila analítica es una **agregación** de vehículos por la combinación de dimensiones publicada en un cuadro. Los CSV son tablas rectangulares en formato largo. `vehiculos` y `poblacion` son cantidades; `tasa_por_1000` es una razón; `anio` es un atributo temporal ordenado; provincia, clase, combustible y servicio son atributos categóricos. Las cardinalidades se calcularon de los CSV procesados:

| Tabla analítica | Grano de una fila | Estructura y cardinalidad | Período / cuadro |
|---|---|---|---|
| `serie_provincial.csv` | año × provincia | 624 filas; 26 años × 24 provincias; conteo `vehiculos` | 2000–2025 / 1 |
| `clase_por_provincia_2025.csv` | provincia × clase | 264 filas; 24 provincias × 11 clases; conteo | 2025 / 7 |
| `combustible_servicio_por_provincia_2025.csv` | provincia × combustible × servicio publicado | 508 filas; 24 provincias, 6 combustibles, 4 servicios; conteo | 2025 / 16 |
| `combustible_servicio_por_clase_2025.csv` | clase × combustible × servicio publicado, **nacional** | 208 filas; 11 clases, 6 combustibles, 4 servicios; conteo | 2025 / 17 |
| `tasa_provincial_2025.csv` | provincia | 24 filas; conteo, población proyectada y tasa por 1.000 | 2025 / 18 |

Los cuadros 2 (provincia × servicio) y 4 (clase × servicio) sirven de controles y no son tablas analíticas del dashboard. Los totales nacionales y marginales se guardan aparte en `totales_oficiales.csv`. No deben sumarse con las filas de detalle ni entre distintas tablas: cada una de las cinco representa una vista del mismo conjunto de vehículos.

**Cruces disponibles:** año × provincia; provincia × clase; provincia × combustible × servicio; clase × combustible × servicio **solo nacional**; provincia con tasa total de 2025. **Cruces ausentes:** provincia × clase × combustible, provincia × clase × servicio, año × clase, año × combustible y tasas históricas. La coincidencia de totales no reconstruye la intersección de dos tabulados. Una fila no publicada en los cruces de combustible no se transforma automáticamente en cero.

## 5. Abstracción de tareas

| Pregunta específica | Acción y objetivo abstractos | Sección y resultado |
|---|---|---|
| ¿Cómo cambió el número anual y cómo se compara mi provincia? | Identificar tendencia temporal, filtrar intervalo y comparar series | Evolución: línea nacional y hasta tres líneas provinciales |
| ¿Qué provincia tiene más vehículos y cuál mayor tasa? | Ordenar, comparar magnitudes e identificar posiciones | Territorio: dos órdenes, provincia destacada y referencia nacional |
| ¿Cuál es la composición por clase y cómo difieren dos provincias? | Agrupar, comparar categorías y consultar proporciones | Clases: barras de composición y barras agrupadas por clase |
| ¿Qué combustible predomina en mi provincia o en una clase nacional? | Filtrar, comparar categorías y consultar detalles por servicio | Combustible: modo provincial (cuadro 16) o nacional por clase (cuadro 17) |

El objetivo general es exploración descriptiva. Las selecciones son **locales**: un filtro de combustible no altera la serie histórica, la clase por provincia ni la tasa oficial.

## 6. Preprocesamiento y verificaciones

El proceso reproducible está en `src/preparar_datos.py`. Lee, sin alterar, las hojas **1, 2, 4, 7, 16, 17 y 18** del libro original. Detecta encabezados, bloque de datos, notas y totales; transforma los cruces en formato largo; separa marginales para control. Los cuadros 2 y 4 verifican servicio frente a los cuadros 16 y 17.

En el cuadro 1, la segunda columna rotulada `2021(d)` se corrigió **solo en la salida procesada** a **2022**: ocupa la posición entre 2021 y 2023, y su total nacional es **2.880.910**, consistente con la tabla 10 de la metodología. Se normalizó `Suv` a `SUV` y `Otros1` a `Otros`; los **12 cambios** y sus celdas de origen están en `cambios_etiquetas.csv`. Se conservaron ceros explícitos y se omitieron combinaciones ausentes sin imputarlas. Las tasas provinciales oficiales se preservaron y se recalcularon para comprobar la fórmula.

Las cinco salidas analíticas son las de la tabla anterior. `totales_oficiales.csv` (347 filas), `cambios_etiquetas.csv` (12) y `notas_fuente.csv` (35) son archivos de auditoría. En esta revisión se ejecutó de nuevo `Preparation.validate()` **sin publicar ni reescribir archivos**: **747 controles correctos, 0 fallos**. Los hashes del libro original y de los ocho CSV procesados fueron iguales antes y después. Se verificaron totales, sumas por provincia, clase, combustible y servicio, marginales, tasas, claves, signos y rango 2000–2025. Véase [preprocesamiento.md](preprocesamiento.md) para reglas y resultados completos.

## 7. Interfaz, zonas e interacciones

```text
┌──────────────────────────────────────────────────────────────────────┐
│ Título breve · total 2025 · variación vs. 2024 · tasa nacional 2025   │
├──────────────────────────────────────────────────────────────────────┤
│ Evolución | Territorio | Clases | Combustible                         │
├──────────────────────────────────────────────────────────────────────┤
│ Título de vista, cuadro fuente, filtros LOCALES                       │
│                                                                      │
│ Gráfico principal: línea, mapa o barras, ejes, leyenda y unidades     │
│ Gráfico complementario / métricas / tabla desplegable, según la vista│
│ Texto interpretativo y avisos sobre cruces no publicados             │
├──────────────────────────────────────────────────────────────────────┤
│ Fuente, enlace, estado de revisión y notas metodológicas             │
└──────────────────────────────────────────────────────────────────────┘
```

El encabezado dice «Vehículos matriculados en Ecuador» y «Evolución 2000–2025 · composición 2025». Sus tarjetas compactas muestran total 2025, variación frente a 2024 y tasa nacional a un decimal; una nota mantiene visible el total 2024 y la tasa a seis decimales. El selector superior cambia la sección. Evolución ofrece intervalo y hasta tres provincias. Territorio inicia con la tasa por 1.000 en un mapa interactivo de 24 provincias; el mismo control alterna a cantidad y ordena el ranking. Pulsar un polígono o usar el selector destaca la provincia en mapa, ficha y ranking. El control de encuadre facilita consultar país completo, continente y Galápagos. Se puede pasar del ranking inicial de diez al de 24 provincias; la seleccionada se muestra aun cuando quede fuera de las diez primeras. **Hasta 640 px**, Territorio presenta el ranking como filas compactas con nombre, puesto y valor completos; en anchos mayores conserva las barras. La referencia nacional permanece encima del ranking. Clases alterna composición nacional o provincial y comparación de dos provincias. Combustible alterna provincia/país y cruce **nacional por clase**, con controles de servicio, combustible y desglose tabular. Hasta 640 px, Clases y Combustible sustituyen las barras por listas compactas con conteos, porcentajes y denominadores, y apilan los controles que compiten por el ancho; en escritorio conservan sus gráficos. Cada control tiene opción «Todas» o «Todos», o una multiselección vacía equivalente. Las tablas exactas de Territorio, Clases y Combustible se abren en desplegables. El panel metodológico común conserva fuente y actualización. El diseño final está en [diseno_visual.md](diseno_visual.md).

## 8. Justificación de marcas y canales

| Vista / gráfico | Marca y canales | Motivo y límite de lectura |
|---|---|---|
| Evolución nacional | **Línea y puntos**; año en posición horizontal, cantidad de vehículos en posición vertical; azul petróleo constante | El orden temporal permite seguir cambios anuales. La línea une observaciones anuales y no prueba una evolución continua entre fechas ni explica causas. El cursor da año sin separador de miles y conteo entero con puntos de miles. |
| Evolución de hasta tres provincias | **Líneas y puntos**; mismo eje temporal, cantidad en posición vertical, color estable por provincia | Facilita comparar trayectorias provinciales entre sí. Se muestra en gráfico separado del total nacional para que la escala nacional no comprima las provincias. Máximo tres colores simultáneos para lectura clara. |
| Territorio, mapa | **Polígonos provinciales** en posición geográfica; relleno azul secuencial claro a oscuro según tasa inicial o cantidad elegida; contorno ámbar para selección | Ubica las provincias y permite seleccionarlas; leyenda y tooltip dan unidad, nombre, vehículos, población y tasa. El área del polígono no representa vehículos: las provincias extensas pueden recibir más atención visual. El ranking aporta la comparación cuantitativa. La ubicación geográfica no indica dónde circulan los vehículos. |
| Territorio por cantidad | **Barras horizontales**; provincia en eje vertical ordenado, cantidad en longitud horizontal; contorno ámbar para la seleccionada | El ranking inicial de diez facilita la lectura; puede ampliarse a 24 y siempre incluye la provincia seleccionada. El contorno se acompaña de texto y no altera el nombre. |
| Territorio por tasa | **Barras horizontales**; tasa por 1.000 en longitud horizontal; azul secuencial claro a oscuro según tasa; línea ámbar de referencia nacional | La escala secuencial refuerza el orden cuantitativo; ticks enteros de 0 a 300 evitan residuos flotantes. «Tasa nacional: 183,0 por 1.000» queda fuera del gráfico para evitar superposición. La tasa depende del denominador poblacional y no es porcentaje de propietarios. |
| Clases, composición | **Barras horizontales** ordenadas; clase en eje vertical, vehículos en longitud, azul petróleo común; etiqueta y cursor con porcentaje | Las barras comparan tamaños de categorías. Se evita un color distinto por clase porque no codifica un atributo adicional. El porcentaje usa el total del país o provincia elegida; cambiar ámbito cambia denominador. |
| Clases, dos provincias | **Barras agrupadas** por clase; cantidad en longitud, color por provincia, clase en posición vertical | La misma escala horizontal permite comparar cantidades clase por clase. Aquí el color distingue provincias; el porcentaje en el cursor usa el total de cada provincia. No incorpora combustible ni servicio. |
| Combustible, provincia o país | **Barras horizontales** ordenadas; combustible en eje vertical, cantidad en longitud, color categórico moderado y fijo por combustible | El color se conserva entre modos; tabla desplegable y cursor muestran cantidad y participación. Las categorías muy pequeñas conservan fila, etiqueta y valor exacto. Los filtros de servicio y combustible se aplican al cuadro 16; el denominador de porcentaje se declara antes del filtro de combustible. |
| Combustible, nacional por clase | **Barras horizontales** con los mismos canales que la vista anterior, pero desde el cuadro 17 | Permite explorar clase × combustible × servicio **nacional**. Un aviso explícito impide leer el resultado como provincial. |

La identidad usa fondo claro suave, texto azul oscuro, azul petróleo y acento ámbar. La aplicación no ofrece un filtro global de provincia, clase y combustible porque ningún cuadro publica esa intersección. Los gráficos nacionales y provinciales no comparten filtros incompatibles. Los porcentajes adaptan su precisión para no mostrar una participación positiva como cero ni una menor a 100 % como 100,0 %; conteo y denominador acompañan el porcentaje. Los ejes y tarjetas indican unidades; etiquetas, tablas y textos ayudan a leer los colores sin depender solo de ellos. En ventana estrecha, las listas textuales ordenadas de Clases y Combustible preservan nombres y cantidades que se comprimían en las barras; el desplegable conserva el detalle exacto. La lista usa orden y posición vertical, y el color queda como apoyo, no como único canal de lectura.

La geometría proviene de la [capa poligonal oficial `INEC_PRO_A`, DPA 2020, Geoportal IDGN del INEC](https://idgn.ecuadorencifras.gob.ec/server/rest/services/Hosted/DPA_2020/FeatureServer/0). La descarga GeoJSON usó `outSR=4326`, `maxAllowableOffset=0.001` y `geometryPrecision=5` para simplificación cartográfica. La capa devolvió 25 elementos: 24 provincias con códigos `01`–`24` y un auxiliar `I*` denominado `ISLA`, excluido. Se verificaron 24 polígonos o multipolígonos, códigos y nombres únicos y unión 1:1 con el cuadro 18. Se normalizaron mayúsculas, tildes y espacios únicamente para la unión; la interfaz conserva los nombres del CSV. La versión geográfica 2020 no equivale a una certificación de límites de 2025.

## 9. Hallazgos verificables en las tablas procesadas

Todos los valores de esta sección se recalcularon por código desde las cinco tablas analíticas; los porcentajes usan los denominadores indicados. Son resultados descriptivos, no explicaciones causales.

| Resultado | Cálculo y denominador | Vista |
|---|---|---|
| **3.138.562** en 2024 y **3.313.390** en 2025; diferencia **174.828** y variación **+5,57 %** | Suma de 24 provincias en `serie_provincial.csv` para cada año; 174.828 / 3.138.562 × 100 | Encabezado: total 2025, variación y nota de base 2024; Evolución: texto comparativo si el intervalo incluye ambos años |
| Tasa nacional 2025 **183,023212 por 1.000** | 3.313.390 vehículos / 18.103.660 habitantes × 1.000; **no** promedio de tasas provinciales | Tarjeta superior y Territorio |
| Guayas registra **761.747** vehículos, el mayor conteo provincial de 2025 | Orden descendente de las 24 filas de `tasa_provincial_2025.csv` | Territorio por vehículos |
| Sucumbíos registra **249,116945 por 1.000**, la mayor tasa provincial de 2025 | 50.850 vehículos / 204.121 habitantes × 1.000; orden descendente de 24 provincias | Territorio por tasa |
| Azuay registra **200.828** vehículos, **4.º** por cantidad, y **240,524673 por 1.000**, **2.º** por tasa | 200.828 / 834.958 habitantes × 1.000; ranking de las 24 provincias | Territorio, provincia seleccionada |
| Motocicletas: **1.027.569** (**31,01 %**) del total 2025 | Suma nacional por clase en `clase_por_provincia_2025.csv`; / 3.313.390 × 100 | Clases, composición nacional |
| Gasolina: **2.793.794** (**84,32 %**) del total 2025 | Suma por combustible en `combustible_servicio_por_provincia_2025.csv`; / 3.313.390 × 100 | Combustible, país y todos los servicios |
| Motocicletas de gasolina: **1.027.312** de **1.027.569** motocicletas (**99,97 %**) | Cuadro 17, `combustible_servicio_por_clase_2025.csv`: 1.027.312 / 1.027.569 × 100 = **99,9749895 %**, redondeado a dos decimales | Combustible, modo nacional por clase «Motocicleta» |
| Servicio particular: **3.071.182** (**92,69 %**) del total 2025 | Suma por servicio en el mismo cuadro 16; / 3.313.390 × 100 | Combustible, filtro/desglose de servicio |

## 10. Revisión visual y figuras

La revisión visual previa comunicada para el proyecto cubrió las cuatro secciones en escritorio y Territorio a unos **390 px**, antes de incorporar el mapa. Allí se detectó que el ranking de barras comprimía nombres, barras y valores. En esta iteración se abrió la aplicación en **Chrome** y se comprobó directamente que el tooltip del mapa muestra datos reales al posar el cursor sobre dos provincias: **Manabí: 327.862 vehículos, 1.715.057 habitantes, 191,17 por 1.000**; **Azuay: 200.828 vehículos, 834.958 habitantes, 240,52 por 1.000**. La selección de ambas actualizó el selector y la ficha. Se revisaron a unos **381 px CSS efectivos** —ventana de 667 px con zoom al 175 %, no una medición exacta de 390 px— la composición de Clases, la comparación Azuay–Manabí, Combustible en modo provincia o país y el modo nacional por clase con Motocicleta. En este último se leyó **1.027.312 / 1.027.569 = 99,97 %** para gasolina. Las listas compactas no mostraron recortes visibles en los estados revisados. Aún queda por comprobar visualmente a 390 px exactos el mapa completo, la lista de Territorio y Evolución, así como el tooltip histórico de 2013. Este último sí se contrastó por código con el CSV: Guayas, **437.049**, y Pichincha, **389.932**, pero **no** en navegador. Las pruebas funcionales verifican los totales **3.138.562** y **3.313.390**, la diferencia **174.828** y la tasa calculada **183,023212 por 1.000**. Aún no hay cinco capturas guardadas; las instrucciones están en [capturas/README.md](capturas/README.md).

Las figuras siguientes son **pies preparados, pendientes de insertar en Word cuando se tomen las capturas**:

- **Figura 1.** Evolución 2000–2025: total nacional, comparación provincial y tarjetas de variación. Archivo previsto: `capturas/evolucion.png`.
- **Figura 2.** Territorio 2025: mapa provincial por tasa, ranking, Azuay destacada y referencia nacional. Archivo previsto: `capturas/territorio.png`.
- **Figura 3.** Clases 2025: composición nacional, barras y porcentajes. Archivo previsto: `capturas/clases.png`.
- **Figura 4.** Combustible 2025, modo provincial: Azuay por combustible y servicio. Archivo previsto: `capturas/combustible_provincial.png`.
- **Figura 5.** Combustible 2025, modo nacional por clase: composición de motocicletas por combustible. Archivo previsto: `capturas/combustible_nacional_clase.png`.

## 11. Limitaciones y conclusiones

La principal limitación analítica es la ausencia de microdatos y de cruces provincia × clase × combustible o series históricas de tasas. Las combinaciones no publicadas no equivalen a ceros conocidos. Los ceros históricos tempranos requieren contexto territorial y administrativo. La serie registra armonización en 2016, actualización territorial en 2017, cambios de registro en 2019 y actualización del dato de 2023; las cifras recientes poseen distintos estados de revisión. La geometría DPA 2020 fue simplificada para el mapa y puede no reflejar ajustes posteriores. El color del mapa, en especial sobre polígonos grandes, no sustituye la lectura del ranking. Ninguna variación histórica se atribuye aquí a una causa sin evidencia.

Existe una **discrepancia documental sobre provincia**: el diccionario y la nota del cuadro 1 hablan de residencia del propietario, mientras el encabezado del cuadro 18 dice «provincia de matriculación vehicular». Por prudencia, la provincia se entiende como la categoría asociada al vehículo en cada tabulado; no se interpreta como lugar de circulación. Los conteos son **vehículos matriculados**, no ventas ni vehículos que necesariamente circulan.

El dashboard permite responder las cuatro preguntas definidas con cuadros compatibles y cifras conciliadas. El mapa añade localización y selección provincial sin cambiar la definición de los indicadores; el ranking conserva la comparación precisa. Se comprobaron en Chrome los tooltips de Manabí y Azuay y las alternativas móviles de Clases y Combustible en los estados detallados; quedan pendientes la revisión exacta de 390 px para Territorio y Evolución y las cinco capturas.

## 12. Referencias

- Instituto Nacional de Estadística y Censos (INEC). (2025). *Estadísticas de Transporte 2025: tabulados de vehículos matriculados*. [Página de Transporte](https://www.ecuadorencifras.gob.ec/transporte/) y [ZIP de tabulados Excel](https://www.ecuadorencifras.gob.ec/documentos/web-inec/Estadisticas_Economicas/Estadistica%20de%20Transporte/ESTRA/2025/2025_ESTRA_TABULADOS_EXCEL.zip). Libro consultado: `1.2025_TABULADOS_VEHÍCULOS_MATRICULADOS_ESTRA_ANUAL.xlsx`.
- INEC. (2026, julio; actualización de un documento elaborado en septiembre de 2022). *Metodología de Estadísticas de Transporte (ESTRA)*. [PDF](https://www.ecuadorencifras.gob.ec/documentos/web-inec/Estadisticas_Economicas/Estadistica%20de%20Transporte/ESTRA/2025/2025_METODOLOGIA_ESTRA.pdf).
- INEC. (2025). *Guía de usuario ESTRA 2025*. [PDF](https://www.ecuadorencifras.gob.ec/documentos/web-inec/Estadisticas_Economicas/Estadistica%20de%20Transporte/ESTRA/2025/2025_ESTRA_GUIA_DE_USUARIO.pdf).
- INEC, Geoportal IDGN. (versión DPA 2020). *INEC_PRO_A, límites provinciales poligonales*. [Servicio ArcGIS REST](https://idgn.ecuadorencifras.gob.ec/server/rest/services/Hosted/DPA_2020/FeatureServer/0). Geometría descargada y simplificada para la vista Territorio.
- Streamlit. (s. f.). *Build dashboards*. [Documentación de diseño](https://docs.streamlit.io/develop/concepts/design/dashboards). Referencia para organización de secciones, indicadores y controles; no se reprodujo una visualización concreta.
- Streamlit. (s. f.). *Charts*. [Documentación de visualizaciones](https://docs.streamlit.io/develop/concepts/design/charts). Referencia de implementación para líneas y barras; no se usaron galerías externas ni visualizaciones ajenas como inspiración visual.

La formulación de historias de usuario sigue el patrón exigido por la documentación del curso. No se consultaron directamente Carroll (2000), Patton (2014) ni Preece, Rogers y Sharp (2015); por ello no se citan como fuentes utilizadas.
