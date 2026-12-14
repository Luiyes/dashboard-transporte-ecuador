"""Dashboard descriptivo de vehículos matriculados, INEC ESTRA 2025."""

from __future__ import annotations

from colorsys import hls_to_rgb
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import pandas as pd
import pydeck as pdk
import streamlit as st

from src.geometria import PALETTE, cargar_mapa, provincia_seleccionada


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "procesada"
GEOMETRY = ROOT / "data" / "geometria" / "provincias_inec_dpa2020_simplificado.geojson"
SOURCE_URL = "https://www.ecuadorencifras.gob.ec/transporte/"
TABULADOS_URL = (
    "https://www.ecuadorencifras.gob.ec/documentos/web-inec/"
    "Estadisticas_Economicas/Estadistica%20de%20Transporte/ESTRA/2025/"
    "2025_ESTRA_TABULADOS_EXCEL.zip"
)
ALL = "Todas"
ALL_SERVICE = "Todos"
INK = "#123B4A"
ACCENT = "#C97936"
CLASS_COLOR = "#216478"
CLASS_NAMES = ["Automóvil", "Autobús", "Camión", "Camioneta", "Furgoneta",
               "SUV", "Motocicleta", "Tanquero", "Tráiler", "Volqueta", "Otra Clase"]
FUEL_COLORS = {
    "Gasolina": "#216478", "Diésel": "#477D8A", "Híbrido": "#709C86",
    "Eléctrico": "#C97936", "Gas licuado de petróleo": "#9C856C",
    "Otro": "#77848A",
}
SEQUENTIAL_BLUE = [
    "#E8F2FC", "#D2E6F8", "#B7D7F1", "#91C1E7", "#69A9DA",
    "#438FCB", "#2875B4", "#185D99", "#104778", "#0B315A",
]


def fmt_int(value: int | float) -> str:
    return f"{int(value):,}".replace(",", ".")


def fmt_decimal(value: float, digits: int = 1) -> str:
    return f"{value:,.{digits}f}".replace(",", "¤").replace(".", ",").replace("¤", ".")


def fmt_percent(value: float) -> str:
    """Evita redondear una proporción positiva a 0 o una menor a 100."""
    exact = Decimal(str(value))
    for digits in range(1, 11):
        rounded = exact.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
        if (exact <= 0 or rounded > 0) and (exact >= 100 or rounded < 100):
            return f"{rounded:,.{digits}f}".replace(",", "¤").replace(".", ",").replace("¤", ".") + " %"
    return "< 0,0000000001 %" if exact > 0 else "100,0 %"


@st.cache_data(show_spinner=False)
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Lee exclusivamente las cinco tablas analíticas, sin marginales de control."""
    series = pd.read_csv(DATA / "serie_provincial.csv", dtype={"anio": "int64", "vehiculos": "int64"})
    classes = pd.read_csv(DATA / "clase_por_provincia_2025.csv", dtype={"vehiculos": "int64"})
    province_fuel = pd.read_csv(
        DATA / "combustible_servicio_por_provincia_2025.csv", dtype={"vehiculos": "int64"}
    )
    class_fuel = pd.read_csv(
        DATA / "combustible_servicio_por_clase_2025.csv", dtype={"vehiculos": "int64"}
    )
    rates = pd.read_csv(
        DATA / "tasa_provincial_2025.csv",
        dtype={"vehiculos": "int64", "poblacion": "int64", "tasa_por_1000": "float64"},
    )
    return series, classes, province_fuel, class_fuel, rates


def color_pieces(categories: list[str], palette: dict[str, str]) -> dict:
    return {
        "type": "piecewise", "show": False, "dimension": "indice_color",
        "pieces": [
            {"value": index, "color": palette[category]}
            for index, category in enumerate(categories)
        ],
    }


def composition_chart(frame: pd.DataFrame, category: str, denominator: int,
                      *, alt: str, key: str, palette: dict[str, str] | None = None) -> None:
    """Barras compactas con conteo exacto y participación verificable."""
    chart = frame.copy().reset_index(drop=True)
    if palette:
        chart["indice_color"] = chart[category].map(
            {name: i for i, name in enumerate(palette)}
        )
    chart["texto"] = [
        f"{fmt_int(value)} · {fmt_percent(part)}"
        for value, part in zip(chart["vehiculos"], chart["porcentaje"])
    ]
    chart["detalle"] = [
        f"{name}<br/>{fmt_int(value)} vehículos<br/>"
        f"{fmt_percent(part)} de {fmt_int(denominator)} vehículos"
        for name, value, part in zip(chart[category], chart["vehiculos"], chart["porcentaje"])
    ]
    spec = {
        "dataset": {"source": chart},
        "grid": {"left": 185, "right": 175, "top": 12, "bottom": 38},
        "tooltip": {"trigger": "item", "formatter": "{@detalle}"},
        "xAxis": {"type": "value", "name": "Vehículos matriculados", "nameLocation": "middle",
                  "nameGap": 28, "axisLabel": {"formatter": "compact"}},
        "yAxis": {"type": "category", "inverse": True,
                  "axisLabel": {"interval": 0, "width": 175, "overflow": "truncate"}},
        "series": [{
            "type": "bar", "name": "Vehículos matriculados", "barWidth": 18,
            "encode": {"x": "vehiculos", "y": category,
                       "tooltip": [category, "detalle"]},
            "itemStyle": {"color": CLASS_COLOR},
            "label": {"show": True, "position": "right", "formatter": "{@texto}"},
        }],
    }
    if palette:
        spec["visualMap"] = color_pieces(list(palette), palette)
        spec["series"][0].pop("itemStyle")
    with st.container(key="desktopcomposition"):
        st.echarts_chart(
            spec,
            key=key,
            height=max(260, 65 + 30 * len(chart)),
            alt=alt,
        )
    with st.container(key="mobilecomposition"):
        st.caption("Lista compacta · vehículos matriculados y participación del ámbito indicado")
        for index, row in enumerate(chart.itertuples(index=False), start=1):
            name = getattr(row, category)
            count = int(row.vehiculos)
            share = float(row.porcentaje)
            with st.container(border=True):
                st.markdown(
                    f"**{index}. {name}**  \n"
                    f"{fmt_int(count)} vehículos · {fmt_percent(share)} "
                    f"de {fmt_int(denominator)}"
                )


def composition_table(frame: pd.DataFrame, category: str, *, alt: str) -> None:
    display = frame[[category, "vehiculos", "porcentaje"]].copy()
    display.columns = [category.capitalize(), "Vehículos", "Participación"]
    display["Vehículos"] = display["Vehículos"].map(fmt_int)
    display["Participación"] = display["Participación"].map(fmt_percent)
    st.dataframe(display, hide_index=True, width="stretch", alt=alt)


def add_share(frame: pd.DataFrame, denominator: int) -> pd.DataFrame:
    result = frame.copy()
    result["porcentaje"] = (result["vehiculos"] / denominator * 100) if denominator else 0.0
    return result


def _seleccionar_desde_mapa() -> None:
    province = provincia_seleccionada(st.session_state.get("terr_mapa"))
    if province in provinces:
        st.session_state["terr_provincia"] = province


st.set_page_config(
    page_title="Vehículos matriculados en Ecuador | INEC ESTRA 2025",
    page_icon=":material/directions_car:", layout="wide",
)
st.html("""<style>
@media (max-width: 640px) {
  .st-key-desktopcomposition, .st-key-clasecomparechart { display: none !important; }
  .st-key-mobilecomposition, .st-key-clasecomparemobile { display: block !important; }
  .st-key-clasecomparecontrols [data-testid="stHorizontalBlock"],
  .st-key-combfiltros [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; }
  .st-key-clasecomparecontrols [data-testid="stColumn"],
  .st-key-combfiltros [data-testid="stColumn"] { min-width: 100% !important; }
}
@media (min-width: 641px) {
  .st-key-mobilecomposition, .st-key-clasecomparemobile { display: none !important; }
}
</style>""")
st.title("Vehículos matriculados en Ecuador")
st.caption("Evolución 2000–2025 · composición 2025")

try:
    series, classes, province_fuel, class_fuel, rates = load_data()
except (FileNotFoundError, ValueError, pd.errors.ParserError) as error:
    st.error(
        "No se pudieron leer las cinco tablas analíticas. Ejecute "
        "`python src/preparar_datos.py` desde la raíz del proyecto y vuelva a cargar la página. "
        f"Detalle: {error}",
        title="Faltan datos procesados",
    )
    st.stop()

national_by_year = series.groupby("anio", as_index=True)["vehiculos"].sum().sort_index()
national_2024 = int(national_by_year.loc[2024])
national_2025 = int(national_by_year.loc[2025])
national_population = int(rates["poblacion"].sum())
national_rate = national_2025 / national_population * 1000
provinces = sorted(rates["provincia"].unique().tolist())


def province_color(name: str) -> str:
    """Color estable por provincia; solo se muestran hasta tres a la vez."""
    index = provinces.index(name)
    red, green, blue = hls_to_rgb((0.55 + index * 0.61803398875) % 1, 0.37, 0.52)
    return f"#{round(red * 255):02X}{round(green * 255):02X}{round(blue * 255):02X}"

change_2025 = national_2025 - national_2024
growth_2025 = change_2025 / national_2024 * 100
with st.container(horizontal=True):
    st.metric("Vehículos 2025", fmt_int(national_2025), border=True)
    st.metric("Variación frente a 2024", f"+{fmt_decimal(growth_2025, 2)} %",
              help=f"2024: {fmt_int(national_2024)}; diferencia: +{fmt_int(change_2025)} vehículos",
              border=True)
    st.metric("Tasa nacional 2025", f"{fmt_decimal(national_rate, 1)} por 1.000",
              help=f"{fmt_int(national_2025)} / {fmt_int(national_population)} × 1.000 = "
                   f"{fmt_decimal(national_rate, 6)} por 1.000 habitantes",
              border=True)
st.caption(f"Base de comparación: 2024, {fmt_int(national_2024)} vehículos · "
           f"Tasa exacta calculada: {fmt_decimal(national_rate, 6)} por 1.000 habitantes")

section = st.segmented_control(
    "Sección", ["Evolución", "Territorio", "Clases", "Combustible"],
    default="Evolución", required=True, key="seccion", width="stretch",
)

if section == "Evolución":
    st.header("Evolución 2000–2025")
    st.caption("¿Cómo cambia el número de vehículos matriculados y cómo se comparan las provincias? · Cuadro 1")
    col_years, col_provinces = st.columns([1, 2], vertical_alignment="bottom")
    with col_years:
        year_range = st.slider(
            "Intervalo de años", min_value=2000, max_value=2025,
            value=(2000, 2025), key="evol_anios", persist_state="session",
        )
    with col_provinces:
        chosen = st.multiselect(
            "Provincias para comparar (máximo tres)", provinces,
            max_selections=3, key="evol_provincias", persist_state="session",
            placeholder="Todas: solo total nacional",
        )
    st.caption("Provincias: " + (", ".join(chosen) if chosen else "Todas (solo total nacional)"))
    start_year, end_year = year_range
    annual = national_by_year.loc[start_year:end_year].reset_index()
    annual.columns = ["Año", "Ecuador"]
    annual["Año"] = annual["Año"].astype(str)
    annual["Conteo"] = annual["Ecuador"].map(fmt_int)
    annual["Detalle"] = [
        f"Año {year}<br/>Ecuador: {count} vehículos"
        for year, count in zip(annual["Año"], annual["Conteo"])
    ]
    st.echarts_chart(
        {
            "dataset": {"source": annual},
            "grid": {"left": 85, "right": 35, "top": 25, "bottom": 50},
            "tooltip": {"trigger": "item", "formatter": "{@Detalle}"},
            "xAxis": {"type": "category", "name": "Año", "boundaryGap": False},
            "yAxis": {"type": "value", "name": "Vehículos", "axisLabel": {"formatter": "compact"}},
            "series": [{"type": "line", "name": "Ecuador", "encode": {"x": "Año", "y": "Ecuador"},
                        "showSymbol": True, "lineStyle": {"width": 3}, "itemStyle": {"color": INK}}],
        },
        height=300, key="linea_nacional", alt="Serie nacional de vehículos matriculados entre los años elegidos",
    )
    if chosen:
        provincial = series[
            series["provincia"].isin(chosen) & series["anio"].between(start_year, end_year)
        ]
        wide = provincial.pivot(index="anio", columns="provincia", values="vehiculos").reset_index()
        wide.columns.name = None
        wide = wide.rename(columns={"anio": "Año"})
        wide["Año"] = wide["Año"].astype(str)
        for index, province in enumerate(chosen):
            wide[f"detalle_{index}"] = [
                f"Año {year}<br/>{province}: {fmt_int(value)} vehículos"
                for year, value in zip(wide["Año"], wide[province])
            ]
        st.subheader("Comparación provincial")
        st.echarts_chart(
            {
                "dataset": {"source": wide},
                "legend": {"top": 0},
                "grid": {"left": 85, "right": 35, "top": 45, "bottom": 50},
                "tooltip": {"trigger": "item"},
                "xAxis": {"type": "category", "name": "Año", "boundaryGap": False},
                "yAxis": {"type": "value", "name": "Vehículos", "axisLabel": {"formatter": "compact"}},
                "series": [
                    {"type": "line", "name": province,
                     "encode": {"x": "Año", "y": province,
                                "tooltip": [f"detalle_{index}"]},
                     "tooltip": {"trigger": "item", "formatter": "{@detalle_" + str(index) + "}"},
                     "showSymbol": True, "itemStyle": {"color": province_color(province)}}
                    for index, province in enumerate(chosen)
                ],
            },
            height=300, key="lineas_provincias",
            alt=f"Evolución de vehículos matriculados para {', '.join(chosen)} en el intervalo elegido",
        )
    if start_year <= 2024 and end_year >= 2025:
        st.markdown(
            f"Entre 2024 y 2025, el total nacional pasó de **{fmt_int(national_2024)}** "
            f"a **{fmt_int(national_2025)}** vehículos: **+{fmt_int(change_2025)}** "
            f"(**{fmt_decimal(growth_2025, 2)} %** respecto de 2024). "
            "Esta comparación describe los registros; "
            "no identifica las causas del cambio."
        )
    else:
        st.info("La diferencia y la variación 2024–2025 se muestran cuando el intervalo incluye ambos años.")
    with st.expander("Notas para interpretar la serie histórica"):
        st.markdown(
            "- **2025 es provisional**; **2023 y 2024 son semidefinitivos**.\n"
            "- La serie fue armonizada en 2016. En 2017 se actualizó la asignación "
            "territorial de Esmeraldas y Santo Domingo de los Tsáchilas por La Concordia.\n"
            "- En 2019 la ANT registró más bajas y menos renovaciones de matrícula. "
            "El dato de 2023 fue actualizado posteriormente.\n"
            "- Los ceros históricos tempranos de algunas provincias requieren contexto "
            "territorial o de registro; no prueban ausencia real de vehículos."
        )

elif section == "Territorio":
    st.header("Territorio 2025")
    st.caption("¿Dónde se concentran los conteos y cómo cambia el orden al considerar la población? · Cuadro 18")
    st.html("""<style>@media(max-width:640px){
      .st-key-terrcontrols [data-testid="stHorizontalBlock"]{flex-wrap:wrap!important}
      .st-key-terrcontrols [data-testid="stColumn"]{min-width:100%!important}
    }</style>""")
    with st.container(key="terrcontrols"):
        c1, c2, c3 = st.columns([1, 1, 1], vertical_alignment="bottom")
        with c1:
            indicator = st.segmented_control(
                "Mostrar y ordenar por", ["Tasa por 1.000", "Vehículos"], default="Tasa por 1.000",
                required=True, key="terr_indicador", persist_state="session",
            )
        with c2:
            selected_province = st.selectbox(
                "Provincia para destacar", [ALL] + provinces,
                key="terr_provincia", persist_state="session",
            )
        with c3:
            show_all = st.toggle("Ver las 24 provincias", key="terr_todas", persist_state="session")
    metric_col = "vehiculos" if indicator == "Vehículos" else "tasa_por_1000"
    st.caption("Mapa provincial INEC (DPA 2020). Pulse una provincia para destacarla también en el ranking y la ficha. Acerque o desplace el mapa para explorar las islas.")
    focus = st.selectbox(
        "Encuadre del mapa", ["Todo el país", "Continente", "Galápagos"],
        key="terr_encuadre", persist_state="session",
    )
    center = {
        "Todo el país": (-1.7, -83.5, 4.7),
        "Continente": (-1.5, -78.9, 5.6),
        "Galápagos": (-0.8, -90.5, 6.2),
    }[focus]
    try:
        geometry = cargar_mapa(
            GEOMETRY, rates.to_dict("records"), metric_col,
            selected_province if selected_province != ALL else None,
        )
    except (FileNotFoundError, KeyError, ValueError) as error:
        st.error(f"No se pudo verificar la capa provincial: {error}")
        st.stop()
    map_layer = pdk.Layer(
        "GeoJsonLayer", data=geometry, id="provincias", pickable=True,
        auto_highlight=True, filled=True, stroked=True,
        get_fill_color="properties.fill_color",
        get_line_color="properties.line_color",
        get_line_width="properties.line_width",
        line_width_units="'pixels'", line_width_min_pixels=1,
    )
    map_tooltip = {
        "html": "<b>{provincia}</b><br/>"
                "Vehículos: {vehiculos_texto}<br/>"
                "Población proyectada: {poblacion_texto}<br/>"
                "Tasa: {tasa_texto} por 1.000 habitantes",
        "style": {"backgroundColor": "#123B4A", "color": "#FFFFFF", "fontSize": "13px"},
    }
    st.pydeck_chart(
        pdk.Deck(
            layers=[map_layer],
            initial_view_state=pdk.ViewState(latitude=center[0], longitude=center[1], zoom=center[2]),
            map_style=None, tooltip=map_tooltip,
        ),
        key="terr_mapa", on_select=_seleccionar_desde_mapa,
        selection_mode="single-object", height=390,
        alt=f"Mapa de las 24 provincias de Ecuador coloreadas por {indicator.lower()} en 2025. "
            "Puede seleccionar una provincia; el ranking y el selector ofrecen la misma información.",
    )
    legend_unit = "vehículos matriculados" if indicator == "Vehículos" else "vehículos por 1.000 habitantes"
    min_value, max_value = rates[metric_col].min(), rates[metric_col].max()
    format_legend = fmt_int if indicator == "Vehículos" else lambda value: fmt_decimal(value, 1)
    st.html(
        '<div style="max-width:520px;color:#123B4A;font-size:0.9rem">'
        f'<strong>Color · {legend_unit}</strong><div style="height:12px;border-radius:4px;'
        f'background:linear-gradient(90deg,{",".join(PALETTE)})"></div>'
        f'<div style="display:flex;justify-content:space-between">'
        f'<span>{format_legend(min_value)}</span><span>{format_legend(max_value)}</span></div></div>'
    )
    st.caption("El color indica el valor provincial del cuadro 18; no representa el lugar donde circulan los vehículos. El contorno ámbar marca la selección.")
    full_rank = rates.sort_values([metric_col, "provincia"], ascending=[False, True]).copy()
    visible_names = set(full_rank.head(10)["provincia"])
    if selected_province != ALL:
        visible_names.add(selected_province)
    ordered = (full_rank if show_all else full_rank[full_rank["provincia"].isin(visible_names)]).copy()
    ordered["Provincia"] = ordered["provincia"]
    ordered["valor"] = ordered[metric_col]
    ordered["valor_destacado"] = ordered["valor"].where(
        ordered["provincia"] == selected_province
    )
    ordered["valor_texto"] = ordered[metric_col].map(
        fmt_int if indicator == "Vehículos" else lambda value: fmt_decimal(value, 1)
    )
    ordered["detalle"] = [
        f"{row.provincia}<br/>{fmt_int(row.vehiculos)} vehículos matriculados<br/>"
        f"{fmt_decimal(row.tasa_por_1000, 6)} por 1.000 habitantes<br/>"
        f"Población proyectada: {fmt_int(row.poblacion)}"
        for row in ordered.itertuples()
    ]
    ordered["indicador"] = "Vehículos matriculados" if indicator == "Vehículos" else "Vehículos por 1.000 habitantes"
    if not show_all:
        st.caption("Ranking inicial: diez provincias; se añade la seleccionada si queda fuera. "
                   "Active «Ver las 24 provincias» para ampliar.")
    if indicator == "Tasa por 1.000":
        st.caption(f"Tasa nacional: **{fmt_decimal(national_rate, 1)} por 1.000** · "
                   f"{fmt_int(national_2025)} vehículos / {fmt_int(national_population)} habitantes. "
                   "En el gráfico de escritorio, la línea vertical marca esa referencia.")
    chart_spec = {
        "dataset": {"source": ordered},
        "grid": {"left": 245, "right": 85, "top": 12, "bottom": 42},
        "tooltip": {"trigger": "item", "formatter": "{@detalle}"},
        "xAxis": {"type": "value", "name": ordered["indicador"].iloc[0],
                  "nameLocation": "middle", "nameGap": 34,
                  "axisLabel": {"formatter": "compact" if indicator == "Vehículos" else "{value}"}},
        "yAxis": {"type": "category", "inverse": True,
                  "axisLabel": {"interval": 0, "width": 225, "overflow": "truncate"}},
        "series": [{"type": "bar", "barWidth": 20,
                    "encode": {"x": "valor", "y": "Provincia"},
                    "itemStyle": {"color": INK},
                    "label": {"show": True, "position": "right", "formatter": "{@valor_texto}"}}],
    }
    if indicator == "Tasa por 1.000":
        chart_spec["xAxis"].update({"min": 0, "max": 300, "interval": 50})
        chart_spec["visualMap"] = {
            "min": 0, "max": 300, "dimension": "valor", "show": False,
            "inRange": {"color": SEQUENTIAL_BLUE},
        }
        chart_spec["series"][0].pop("itemStyle")
        chart_spec["series"][0]["markLine"] = {
            "symbol": "none", "silent": True, "label": {"show": False},
            "lineStyle": {"color": ACCENT, "type": "dashed", "width": 2},
            "data": [{"xAxis": national_rate}],
        }
    if selected_province != ALL:
        chart_spec["series"].append({
            "type": "bar", "name": "Provincia seleccionada", "barWidth": 20,
            "barGap": "-100%", "silent": True, "tooltip": {"show": False},
            "encode": {"x": "valor_destacado", "y": "Provincia"},
            "itemStyle": {"color": "rgba(0,0,0,0)", "borderColor": ACCENT,
                          "borderWidth": 3},
        })
    # El gráfico necesita espacio para los nombres y valores. A 390 px se muestra
    # el mismo ranking como lista de lectura, sin reducir la tipografía.
    st.html("""<style>
    @media (max-width: 640px) {
      .st-key-terrchart { display: none !important; }
      .st-key-terrmobile { display: block !important; }
    }
    @media (min-width: 641px) {
      .st-key-terrmobile { display: none !important; }
    }
    </style>""")
    with st.container(key="terrchart"):
        st.echarts_chart(
            chart_spec, height=max(390, 85 + 29 * len(ordered)), key="ranking_territorial",
            alt=f"Provincias ordenadas por {indicator.lower()} en 2025; "
                f"{full_rank.iloc[0]['provincia']} ocupa el primer lugar",
        )
    with st.container(key="terrmobile"):
        st.caption("Ranking compacto; cada fila conserva el puesto y el valor completo.")
        for row in ordered.itertuples():
            rank = full_rank.index.get_loc(row.Index) + 1
            value_label = (
                f"{fmt_int(row.vehiculos)} vehículos matriculados"
                if indicator == "Vehículos" else
                f"{fmt_decimal(row.tasa_por_1000, 1)} vehículos por 1.000 habitantes"
            )
            selected_label = " · **Seleccionada**" if row.provincia == selected_province else ""
            with st.container(border=True):
                st.markdown(f"**{rank}. {row.provincia}**{selected_label}  \n{value_label}")
    if selected_province != ALL:
        st.caption("La provincia seleccionada se identifica con contorno ámbar en el gráfico y con la palabra «Seleccionada» en el ranking compacto.")
        province = rates.loc[rates["provincia"] == selected_province].iloc[0]
        vehicle_rank = int(rates["vehiculos"].rank(ascending=False, method="min")
                           .loc[province.name])
        rate_rank = int(rates["tasa_por_1000"].rank(ascending=False, method="min")
                        .loc[province.name])
        st.subheader(selected_province)
        with st.container(horizontal=True):
            st.metric("Vehículos matriculados", fmt_int(province["vehiculos"]),
                      help="Cuadro 18; total provincial en 2025", border=True)
            st.metric("Posición por vehículos", f"{vehicle_rank} de 24", border=True)
            st.metric("Tasa por 1.000", fmt_decimal(province["tasa_por_1000"], 2),
                      help="Vehículos provinciales / población provincial × 1.000", border=True)
            st.metric("Posición por tasa", f"{rate_rank} de 24", border=True)
        st.markdown(
            f"**Referencia nacional:** {fmt_int(national_2025)} vehículos y "
            f"{fmt_decimal(national_rate, 6)} por 1.000 habitantes. "
            f"{selected_province} registra {fmt_decimal(province['tasa_por_1000'], 1)} "
            "por 1.000; la comparación no indica dónde circulan esos vehículos."
        )
    else:
        st.markdown(
            f"La primera provincia por **{indicator.lower()}** es "
            f"**{full_rank.iloc[0]['provincia']}**. Seleccione una provincia para ver "
            "sus dos posiciones y la referencia nacional."
        )
    with st.expander("Ver las 24 provincias y sus valores exactos"):
        detail = full_rank[["provincia", "vehiculos", "poblacion", "tasa_por_1000"]].copy()
        detail.columns = ["Provincia", "Vehículos", "Población", "Tasa por 1.000"]
        detail["Vehículos"] = detail["Vehículos"].map(fmt_int)
        detail["Población"] = detail["Población"].map(fmt_int)
        detail["Tasa por 1.000"] = detail["Tasa por 1.000"].map(
            lambda value: fmt_decimal(value, 6)
        )
        st.dataframe(detail, hide_index=True, width="stretch",
                     alt="Valores de vehículos, población y tasa de las 24 provincias")

elif section == "Clases":
    st.header("Clases 2025")
    st.caption("¿Qué clases componen el total y cómo difieren dos provincias? · Cuadro 7")
    mode = st.segmented_control(
        "Tipo de vista", ["Composición", "Comparar dos provincias"],
        default="Composición", required=True, key="clase_modo", persist_state="session",
    )
    if mode == "Composición":
        scope = st.selectbox(
            "Ámbito", [ALL] + provinces, key="clase_ambito", persist_state="session",
        )
        scope_label = "Ecuador" if scope == ALL else scope
        scope_rows = classes if scope == ALL else classes[classes["provincia"] == scope]
        totals = scope_rows.groupby("clase", as_index=False)["vehiculos"].sum()
        totals = totals.sort_values("vehiculos", ascending=False)
        denominator = int(totals["vehiculos"].sum())
        totals = add_share(totals, denominator)
        st.caption(f"Ámbito: **{scope_label}** · Denominador: **{fmt_int(denominator)} vehículos**")
        composition_chart(
            totals, "clase", denominator, key="clase_composicion",
            alt=f"Composición por clase en {scope_label}: {totals.iloc[0]['clase']} es la mayor categoría",
        )
        with st.expander("Ver tabla de clases y valores exactos"):
            composition_table(totals, "clase", alt=f"Vehículos y porcentajes por clase en {scope_label}")
        first = totals.iloc[0]
        st.markdown(
            f"En **{scope_label}**, **{first['clase']}** reúne {fmt_int(first['vehiculos'])} vehículos "
            f"({fmt_percent(first['porcentaje'])} de {fmt_int(denominator)})."
        )
    else:
        with st.container(key="clasecomparecontrols"):
            col_a, col_b = st.columns(2)
            with col_a:
                province_a = st.selectbox(
                    "Primera provincia", [ALL] + provinces,
                    key="clase_prov_a", persist_state="session",
                )
            with col_b:
                province_b = st.selectbox(
                    "Segunda provincia", [ALL] + [p for p in provinces if p != province_a],
                    key="clase_prov_b", persist_state="session",
                )
        if province_a == ALL or province_b == ALL:
            st.info("Elija dos provincias para comparar. «Todas» vuelve a la vista sin comparación.")
        else:
            subset = classes[classes["provincia"].isin([province_a, province_b])]
            pivot = subset.pivot(index="clase", columns="provincia", values="vehiculos")
            if pivot[[province_a, province_b]].isna().any().any():
                st.error("Faltan combinaciones provincia × clase en el cuadro 7. No se imputan ceros.")
                st.stop()
            pivot = pivot[[province_a, province_b]].reset_index()
            pivot.columns.name = None
            pivot["total_comparado"] = pivot[province_a] + pivot[province_b]
            pivot = pivot.sort_values("total_comparado", ascending=False)
            total_a = int(pivot[province_a].sum())
            total_b = int(pivot[province_b].sum())
            pivot[f"{province_a} · detalle"] = [
                f"{fmt_int(v)} ({fmt_percent(v / total_a * 100)})" for v in pivot[province_a]
            ]
            pivot[f"{province_b} · detalle"] = [
                f"{fmt_int(v)} ({fmt_percent(v / total_b * 100)})" for v in pivot[province_b]
            ]
            for index, (province, total) in enumerate(((province_a, total_a), (province_b, total_b))):
                pivot[f"detalle_{index}"] = [
                    f"{clase}<br/>{province}: {fmt_int(value)} vehículos<br/>"
                    f"{fmt_percent(value / total * 100)} de {fmt_int(total)} vehículos"
                    for clase, value in zip(pivot["clase"], pivot[province])
                ]
            st.caption(
                f"Denominadores: {province_a}, {fmt_int(total_a)}; "
                f"{province_b}, {fmt_int(total_b)} vehículos matriculados."
            )
            with st.container(key="clasecomparechart"):
                st.echarts_chart(
                    {
                    "dataset": {"source": pivot},
                    "legend": {"top": 0},
                    "grid": {"left": 165, "right": 50, "top": 45, "bottom": 50},
                    "tooltip": {"trigger": "item"},
                    "xAxis": {"type": "value", "name": "Vehículos matriculados",
                              "nameLocation": "middle", "nameGap": 30,
                              "axisLabel": {"formatter": "compact"}},
                    "yAxis": {"type": "category", "inverse": True},
                    "series": [
                        {"type": "bar", "name": province_a, "encode": {
                            "x": province_a, "y": "clase",
                            "tooltip": ["detalle_0"]},
                         "tooltip": {"formatter": "{@detalle_0}"},
                         "itemStyle": {"color": province_color(province_a)}},
                        {"type": "bar", "name": province_b, "encode": {
                            "x": province_b, "y": "clase",
                            "tooltip": ["detalle_1"]},
                         "tooltip": {"formatter": "{@detalle_1}"},
                         "itemStyle": {"color": province_color(province_b)}},
                    ],
                    },
                    height=470, key="clase_comparacion",
                    alt=f"Comparación por clase entre {province_a} y {province_b} en 2025",
                )
            with st.container(key="clasecomparemobile"):
                st.caption("Cada porcentaje usa el total de su provincia, indicado arriba.")
                for _, row in pivot.iterrows():
                    with st.container(border=True):
                        st.markdown(
                            f"**{row['clase']}**  \n"
                            f"{province_a}: {fmt_int(row[province_a])} vehículos "
                            f"({fmt_percent(row[province_a] / total_a * 100)})  \n"
                            f"{province_b}: {fmt_int(row[province_b])} vehículos "
                            f"({fmt_percent(row[province_b] / total_b * 100)})"
                        )
            st.markdown(
                f"**{province_a}** registra {fmt_int(total_a)} vehículos; "
                f"**{province_b}**, {fmt_int(total_b)}. Las barras comparan cantidades "
                "y los detalles al pasar el cursor muestran porcentajes dentro de cada provincia."
            )
    st.info("El cuadro 7 no publica combustible ni servicio por provincia y clase; estos filtros no se aplican aquí.")

elif section == "Combustible":
    st.header("Combustible 2025")
    st.caption("¿Cómo se distribuyen los vehículos por combustible y servicio en cada ámbito publicado?")
    mode = st.segmented_control(
        "Ámbito del cruce", ["Provincia o país", "Nacional por clase"],
        default="Provincia o país", required=True, key="comb_modo", persist_state="session",
    )
    if mode == "Provincia o país":
        st.caption("Fuente: cuadro 16 · Provincia × combustible × servicio · «Todas» = total nacional")
        scope = st.selectbox(
            "Provincia", [ALL] + provinces, key="comb_provincia", persist_state="session",
        )
        base = province_fuel if scope == ALL else province_fuel[province_fuel["provincia"] == scope]
        scope_label = "Ecuador" if scope == ALL else scope
        st.caption("Ámbito provincial o país · Cuadro 16. No existe provincia × clase × combustible.")
    else:
        st.caption("Fuente: cuadro 17 · Cruce NACIONAL de clase × combustible × servicio")
        scope = st.selectbox(
            "Clase de vehículo", [ALL] + CLASS_NAMES,
            key="comb_clase", persist_state="session",
        )
        base = class_fuel if scope == ALL else class_fuel[class_fuel["clase"] == scope]
        scope_label = "Ecuador, todas las clases" if scope == ALL else f"Ecuador, {scope}"
        st.info("**Vista NACIONAL por clase.** El cuadro 17 no contiene provincia; "
                "esta selección no se combina con una provincia.")
    with st.container(key="combfiltros"):
        c1, c2 = st.columns(2)
        with c1:
            service = st.selectbox(
                "Servicio", [ALL_SERVICE, "Particular", "Alquiler", "Estado", "Otros"],
                key=f"comb_servicio_{'prov' if mode == 'Provincia o país' else 'clase'}",
                persist_state="session",
            )
        with c2:
            fuel = st.selectbox(
                "Combustible", [ALL_SERVICE] + list(FUEL_COLORS),
                key=f"comb_filtro_{'prov' if mode == 'Provincia o país' else 'clase'}",
                persist_state="session",
            )
    base_service = base if service == ALL_SERVICE else base[base["servicio"] == service]
    denominator = int(base_service["vehiculos"].sum())
    shown = base_service if fuel == ALL_SERVICE else base_service[base_service["combustible"] == fuel]
    totals = shown.groupby("combustible", as_index=False)["vehiculos"].sum()
    totals = add_share(totals.sort_values("vehiculos", ascending=False), denominator)
    service_label = "todos los servicios" if service == ALL_SERVICE else f"servicio {service.lower()}"
    st.caption(
        f"Ámbito: {scope_label}; {service_label}. Denominador de participación: "
        f"{fmt_int(denominator)} vehículos, antes del filtro de combustible."
    )
    if totals.empty:
        st.info("No hay filas publicadas para esta combinación. No se interpreta como cero.")
    else:
        with st.container(horizontal=True):
            st.metric("Vehículos del ámbito y servicio", fmt_int(denominator), border=True)
            if fuel != ALL_SERVICE:
                st.metric(f"Vehículos con {fuel.lower()}",
                          fmt_int(int(totals["vehiculos"].sum())), border=True)
        composition_chart(
            totals, "combustible", denominator, palette=FUEL_COLORS,
            key="comb_composicion",
            alt=f"Composición por combustible de {scope_label} y {service_label}; "
                f"{totals.iloc[0]['combustible']} tiene la mayor cantidad visible",
        )
        with st.expander("Ver tabla de combustibles y valores exactos"):
            composition_table(totals, "combustible",
                              alt=f"Cantidad y participación por combustible en {scope_label}")
        if fuel == ALL_SERVICE:
            first = totals.iloc[0]
            st.markdown(
                f"En **{scope_label}** y **{service_label}**, **{first['combustible']}** "
                f"representa {fmt_percent(first['porcentaje'])} del total de "
                f"{fmt_int(denominator)} vehículos."
            )
        else:
            selected = totals.iloc[0]
            st.markdown(
                f"**{fuel}** suma {fmt_int(selected['vehiculos'])} vehículos "
                f"({fmt_percent(selected['porcentaje'])} del ámbito y servicio elegidos)."
            )
    breakdown = st.toggle(
        "Mostrar desglose por servicio", key="comb_desglose", persist_state="session",
        help="Muestra las combinaciones publicadas en el cuadro de este modo.",
    )
    if breakdown:
        detailed = shown.groupby(["combustible", "servicio"], as_index=False)["vehiculos"].sum()
        detailed["vehiculos"] = detailed["vehiculos"].map(fmt_int)
        detailed.columns = ["Combustible", "Servicio", "Vehículos"]
        st.dataframe(
            detailed, hide_index=True, width="stretch",
            alt=f"Desglose por combustible y servicio en {scope_label}",
        )
    st.caption("«Otro» combustible indica tipo no registrado; «Otros» servicio es una categoría distinta.")

st.divider()
with st.expander("Fuente y metodología"):
    st.markdown(
        f"**Fuente:** [INEC, Estadísticas de Transporte (ESTRA) 2025]({SOURCE_URL}), "
        f"[tabulados Excel oficiales]({TABULADOS_URL}); "
        "[geometría provincial INEC DPA 2020](https://idgn.ecuadorencifras.gob.ec/server/rest/services/Hosted/DPA_2020/FeatureServer/0). "
        "Los tabulados registran vehículos motorizados matriculados con datos de la ANT. "
        "**Estado:** 2025 provisional; 2023–2024 semidefinitivos. "
        "Son **vehículos matriculados**, no ventas ni vehículos que necesariamente circulan. "
        "El diccionario y la nota de la serie describen la provincia como residencia "
        "del propietario; el encabezado del cuadro de tasas usa «provincia de "
        "matriculación vehicular». Se conserva esta discrepancia documental y no "
        "se interpreta la provincia como lugar de circulación."
    )
