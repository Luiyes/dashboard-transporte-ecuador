# Vehículos matriculados en Ecuador: evolución y composición

Este proyecto prepara los cuadros de vehículos matriculados del INEC y muestra cuatro vistas interactivas en Streamlit. El proceso de preparación lee `data/original/` sin modificarlo y escribe CSV en `data/procesada/` y el informe `informe/preprocesamiento.md`. La aplicación lee solo las cinco tablas analíticas procesadas.

## Ejecutar en Windows PowerShell

Desde la raíz del proyecto, con Python 3.11 o posterior instalado:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\preparar_datos.py
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Si el comando `py -3.11` no está disponible, use `python -m venv .venv` en la primera línea. El script requiere el libro original descomprimido en `data/original/2025_ESTRA_TABULADOS_EXCEL/`. Cada ejecución regenera las salidas. Si falla una conciliación, termina con un mensaje que indica el cuadro, la diferencia y las filas que contribuyen al cálculo, sin publicar nuevos CSV.

Las tablas analíticas tienen un archivo por cruce disponible. `totales_oficiales.csv` contiene marginales para auditoría y no debe mezclarse con esas tablas para sumar vehículos. `cambios_etiquetas.csv` registra las normalizaciones realizadas y `notas_fuente.csv` conserva las notas detectadas en el Excel. Los cuadros 2 y 4 sirven como controles de los cruces de servicio y no producen una tabla analítica adicional.

Streamlit mostrará una dirección local, normalmente `http://localhost:8501`, para abrir el dashboard. Cada sección tiene filtros propios. Territorio incorpora un mapa provincial poligonal del geoportal INEC (DPA 2020) desde `data/geometria/provincias_inec_dpa2020_simplificado.geojson`; el mapa y el ranking usan los valores del cuadro 18. Pulse un polígono o use el selector para destacar una provincia. En combustible, el modo provincial usa el cuadro 16 y el modo por clase usa el cuadro 17 a nivel nacional; no existe un filtro que combine provincia, clase y combustible. El diseño de las vistas y la procedencia de la geometría están en `informe/diseno_visual.md`.

El informe técnico está en `informe/reporte_proyecto.md` y la matriz de la rúbrica oficial en `informe/revision_rubrica.md`. La revisión visual previa cubrió las cuatro secciones en escritorio y detectó la compresión de Territorio a 390 px. Para comprobar la nueva vista compacta, revisar los otros modos en ancho estrecho y guardar las capturas pendientes, siga `informe/capturas/README.md`.
