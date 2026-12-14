# Revisión de la rúbrica oficial — Fase 2

Los criterios y pesos de esta tabla fueron facilitados por el usuario. La columna de estado indica evidencia preparada y pendientes verificables; no constituye una calificación del docente.

| Criterio oficial | Puntos | Evidencia en informe o aplicación | Pendiente |
|---|---:|---|---|
| Dashboard funcional | 30 | `app.py`; cuatro secciones y filtros locales. Territorio añade mapa interactivo de 24 polígonos INEC DPA 2020, indicador inicial de tasa, alternancia a cantidad y selección enlazada al selector, ficha y ranking; el ranking compacto persiste hasta 640 px. Chrome mostró tooltips reales de Manabí y Azuay y actualizó sus selecciones. A unos 381 px CSS efectivos se revisaron Clases en composición y comparación Azuay–Manabí, y Combustible en ambos ámbitos; las listas compactas mantienen conteos, porcentajes y denominadores. Pruebas estructurales sin excepciones; unión 1:1 de 24 provincias. | Comprobar a 390 px exactos el mapa completo, la lista de Territorio y Evolución; revisar tooltip histórico de 2013 y guardar las cinco capturas. |
| Reporte: descripción del problema y cómo el proyecto lo resuelve | 5 | `reporte_proyecto.md`, §1; alcance y conclusión en §11. | Ninguno documental. |
| Reporte: enlace y descripción de los datos | 5 | `reporte_proyecto.md`, §3 y §4; enlace a ESTRA 2025 y al geoportal INEC DPA 2020, institución, libro, período, cobertura, unidad y revisión. | Ninguno documental. |
| Reporte: descripción del preprocesamiento | 5 | `reporte_proyecto.md`, §6; `preprocesamiento.md`; script reproducible y 747 controles. | Ninguno documental. |
| Reporte: escenario de uso | 5 | `reporte_proyecto.md`, §2; usuario hipotético, cuatro historias y recorrido. | Ninguno documental. |
| Reporte: descripción de la abstracción de los datos | 15 | `reporte_proyecto.md`, §4; grano, estructuras, atributos, cardinalidades y cruces disponibles y ausentes. | Ninguno documental. |
| Reporte: descripción de la abstracción de las tareas | 15 | `reporte_proyecto.md`, §5; preguntas, acciones/objetivos y secciones. | Ninguno documental. |
| Reporte: justificación de marcas y canales | 20 | `reporte_proyecto.md`, §8; marca, posición, longitud, color, motivo y límites para líneas, barras, listas móviles y mapa coroplético. | Confirmar legibilidad completa del mapa a 390 px exactos. |
| **Total** | **100** | Cobertura documental y pruebas registradas. | Capturas y comprobaciones visuales señaladas. |

## Comprobaciones ejecutadas en esta revisión

- `Preparation.validate()`: **747 controles correctos; 0 fallos**, sin volver a publicar los CSV.
- Hashes del libro original y de los ocho CSV procesados: **idénticos antes y después**.
- Valores nacionales: **3.138.562** (2024), **3.313.390** (2025), diferencia **174.828**, tasa **183,023212 por 1.000** con población **18.103.660**.
- API de pruebas de Streamlit: Evolución (base y comparación), Territorio (tasa y Azuay), Clases (composición y dos provincias), Combustible (provincial y nacional por clase), **sin excepciones**.
- La revisión anterior de escritorio y Territorio a 390 px fue informada por el usuario. En esta iteración se abrió Chrome: se verificaron los tooltips corregidos y la selección de Manabí y Azuay. A unos 381 px CSS efectivos (ventana de 667 px con zoom de 175 %) se inspeccionaron visualmente Clases en composición y comparación Azuay–Manabí, Combustible en modo provincia o país y el modo nacional por clase con Motocicleta. No se observó recorte en esas listas. No se han verificado visualmente el tooltip de 2013, Evolución y el mapa completo a 390 px exactos. Las cinco capturas siguen pendientes.
- El cuadro 17 confirma motocicletas de gasolina: **1.027.312 / 1.027.569 × 100 = 99,9749895 %**, que a dos decimales es **99,97 %**.
- Geometría INEC `INEC_PRO_A`, DPA 2020: 24 polígonos o multipolígonos tras excluir el elemento auxiliar `I*` («ISLA»); 24 códigos y nombres únicos unidos 1:1 con el cuadro 18. Azuay: **200.828**, **834.958**, **240,524673**; Esmeraldas: **55.837**, **605.377**, **92,235087**. El tooltip en Chrome mostró Azuay (**200.828**, **834.958**, **240,52**) y Manabí (**327.862**, **1.715.057**, **191,17**) con nombres y unidades reales, y la selección actualizó selector y ficha.
