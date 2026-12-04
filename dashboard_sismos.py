
import colorsys
import glob
import os
import re

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio


COLOR_BASE = "#E35B35"

MONOCROMATICO = ["#F8D3C9", "#F0A48F", "#E35B35", "#AB3717", "#6C230F"]   
COMPLEMENTARIO = ["#E35B35", "#1783A1"]                                     
TRIADICO = ["#E35B35", "#81DA94", "#362183"]                                
TETRADICO = ["#E35B35", "#0F6F8A", "#D6B5E3", "#A5E28D"]                    
ANALOGO = ["#F9C31F", "#F48925", "#E35B35", "#B62025", "#7E1B37", "#49122E"]  
SECUENCIAL = ["#FBE074", "#FAA52E", "#E35B35", "#A51D34", "#52143D"]        
DIVERGENTE = ["#136D86", "#69BCD3", "#F3F4F6", "#F09075", "#AE3513"]        

TEXTO = "#1F2937"
TEXTO_SUAVE = "#6B7280"
REJILLA = "#E5E7EB"
GRIS = "#9CA3AF"
CONTORNO = "#374151"


def hls_a_hex(h, l, s):
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360, l, s)
    return "#%02X%02X%02X" % tuple(round(x * 255) for x in (r, g, b))


def generar_esquemas(h=13):
    """Reconstruye los esquemas girando el tono del color base en el círculo cromático."""
    return {
        "Monocromático": [hls_a_hex(h, l, 0.76) for l in (0.88, 0.75, 0.55, 0.38, 0.24)],
        "Complementario": [hls_a_hex(h, 0.55, 0.76), hls_a_hex(h + 180, 0.36, 0.75)],
        "Triádico": [hls_a_hex(h, 0.55, 0.76), hls_a_hex(h + 120, 0.68, 0.55), hls_a_hex(h + 240, 0.32, 0.6)],
        "Tetrádico": [hls_a_hex(h, 0.55, 0.76), hls_a_hex(h + 180, 0.30, 0.8),
                      hls_a_hex(h + 270, 0.80, 0.45), hls_a_hex(h + 90, 0.72, 0.6)],
    }


def contraste(c1, c2="#FFFFFF"):
    """Razón de contraste WCAG entre dos colores."""
    def lum(c):
        v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    a, b = sorted([lum(c1), lum(c2)], reverse=True)
    return round((a + 0.05) / (b + 0.05), 1)


def figura_paletas():
    """Muestra todas las paletas como franjas de color con su código HEX."""
    paletas = {"Monocromático": MONOCROMATICO, "Complementario": COMPLEMENTARIO, "Triádico": TRIADICO,
               "Tetrádico": TETRADICO, "Análogo": ANALOGO, "Secuencial": SECUENCIAL, "Divergente": DIVERGENTE}
    fig = go.Figure()
    for fila, (nombre, colores) in enumerate(paletas.items()):
        ancho = 1 / len(colores)
        for i, c in enumerate(colores):
            fig.add_shape(type="rect", x0=i * ancho, x1=(i + 1) * ancho, y0=-fila - 0.42, y1=-fila + 0.42,
                          fillcolor=c, line=dict(color="white", width=2))
            fig.add_annotation(x=(i + 0.5) * ancho, y=-fila, text=c, showarrow=False,
                               font=dict(size=11, color="white" if contraste(c) > 3 else TEXTO))
    fig.update_xaxes(visible=False, range=[0, 1])
    fig.update_yaxes(range=[-len(paletas) + 0.5, 0.5], tickvals=[-i for i in range(len(paletas))],
                     ticktext=list(paletas), showgrid=False, zeroline=False)
    fig.update_layout(title="Esquemas de color del proyecto (derivados del naranja lava #E35B35)",
                      height=420, margin=dict(l=120, r=20, t=60, b=20), plot_bgcolor="white")
    return fig



pio.templates["sismos"] = go.layout.Template(layout=dict(
    font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=13, color=TEXTO),
    title=dict(font=dict(size=19), x=0.01, xanchor="left"),
    paper_bgcolor="white", plot_bgcolor="white", colorway=TETRADICO,
    hoverlabel=dict(bgcolor="white", bordercolor=CONTORNO, font=dict(size=12, color=TEXTO)),
    xaxis=dict(gridcolor=REJILLA, zeroline=False, linecolor=GRIS, ticks="outside", tickcolor=GRIS),
    yaxis=dict(gridcolor=REJILLA, zeroline=False, linecolor=GRIS, ticks="outside", tickcolor=GRIS),
    legend=dict(bgcolor="rgba(255,255,255,0.85)", bordercolor=REJILLA, borderwidth=1),
    margin=dict(l=70, r=30, t=90, b=60),
))
pio.templates.default = "plotly_white+sismos"


def titulo(texto, subtitulo):
    return f"<b>{texto}</b><br><sup style='color:{TEXTO_SUAVE}'>{subtitulo}</sup>"



KAGGLE_DATASET = "johnr0s/ssn-unam-sismos-1925-2023"
KAGGLE_URL = "https://www.kaggle.com/datasets/" + KAGGLE_DATASET

ESTADOS = {
    "AGS": "Aguascalientes", "BC": "Baja California", "BCS": "Baja California Sur", "CAMP": "Campeche",
    "CHIS": "Chiapas", "CHIH": "Chihuahua", "COAH": "Coahuila", "COL": "Colima", "CDMX": "Ciudad de México",
    "DF": "Ciudad de México", "DGO": "Durango", "GTO": "Guanajuato", "GRO": "Guerrero", "HGO": "Hidalgo",
    "JAL": "Jalisco", "MEX": "Estado de México", "EDOMEX": "Estado de México", "MICH": "Michoacán",
    "MOR": "Morelos", "NAY": "Nayarit", "NL": "Nuevo León", "OAX": "Oaxaca", "PUE": "Puebla",
    "QRO": "Querétaro", "QR": "Quintana Roo", "Q ROO": "Quintana Roo", "SLP": "San Luis Potosí",
    "SIN": "Sinaloa", "SON": "Sonora", "TAB": "Tabasco", "TAMS": "Tamaulipas", "TAMPS": "Tamaulipas",
    "TLAX": "Tlaxcala", "VER": "Veracruz", "YUC": "Yucatán", "ZAC": "Zacatecas",
}
REGIONES = {
    "Pacífico Sur": ["Jalisco", "Colima", "Michoacán", "Guerrero", "Oaxaca", "Chiapas"],
    "Noroeste": ["Baja California", "Baja California Sur", "Sonora", "Sinaloa", "Nayarit", "Chihuahua", "Durango"],
    "Centro": ["Ciudad de México", "Estado de México", "Morelos", "Puebla", "Tlaxcala", "Hidalgo", "Querétaro",
               "Guanajuato", "Aguascalientes", "Zacatecas", "San Luis Potosí"],
    "Golfo y Sureste": ["Veracruz", "Tabasco", "Campeche", "Yucatán", "Quintana Roo", "Tamaulipas",
                        "Nuevo León", "Coahuila"],
}
ESTADO_A_REGION = {e: r for r, lista in REGIONES.items() for e in lista}
ORDEN_REGIONES = ["Pacífico Sur", "Noroeste", "Centro", "Golfo y Sureste", "Fuera de México"]
COLOR_REGION = dict(zip(ORDEN_REGIONES, TETRADICO + [GRIS]))
SIMBOLO_REGION = dict(zip(ORDEN_REGIONES, ["circle", "diamond", "square", "triangle-up", "x"]))

ORDEN_MAGNITUD = ["Micro (<3)", "Menor (3–3.9)", "Ligero (4–4.9)", "Moderado (5–5.9)", "Fuerte (6–6.9)", "Mayor (≥7)"]
ORDEN_PROFUNDIDAD = ["Somero (<70 km)", "Intermedio (70–300 km)", "Profundo (>300 km)"]
COLOR_PROFUNDIDAD = dict(zip(ORDEN_PROFUNDIDAD, TRIADICO))
DIRECCIONES = ["NORTE", "NORESTE", "ESTE", "SURESTE", "SUR", "SUROESTE", "OESTE", "NOROESTE"]
ABREV_DIR = dict(zip(DIRECCIONES, ["N", "NE", "E", "SE", "S", "SO", "O", "NO"]))
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def buscar_csv():
    """Busca el CSV de Kaggle en la carpeta actual; si no está, lo descarga con kagglehub."""
    locales = glob.glob("SSNMX_catalogo*.csv") + glob.glob("**/SSNMX_catalogo*.csv", recursive=True)
    if locales:
        return locales[0]
    import kagglehub
    carpeta = kagglehub.dataset_download(KAGGLE_DATASET)
    return glob.glob(os.path.join(carpeta, "**", "*.csv"), recursive=True)[0]


def leer_csv(ruta):
    """Lee el catálogo detectando codificación y posibles líneas de encabezado/pie del SSN."""
    for codificacion in ("utf-8", "latin-1"):
        try:
            with open(ruta, encoding=codificacion) as f:
                saltar = 0
                for linea in f:
                    if linea.lstrip().startswith("Fecha"):
                        break
                    saltar += 1
            crudo = pd.read_csv(ruta, encoding=codificacion, skiprows=saltar, dtype=str,
                                on_bad_lines="skip", skipinitialspace=True)
            crudo.columns = [c.strip() for c in crudo.columns]
            return crudo
        except UnicodeDecodeError:
            continue
    raise ValueError("No se pudo leer el archivo")


def clase_magnitud(m):
    return pd.cut(m, [-np.inf, 3, 4, 5, 6, 7, np.inf], right=False, labels=ORDEN_MAGNITUD)


def limpiar(crudo):
    df = pd.DataFrame()
    fecha = (crudo["Fecha local"].str.strip() + " " + crudo["Hora local"].str.strip())
    df["fecha"] = pd.to_datetime(fecha, format="%d/%m/%Y %H:%M:%S", errors="coerce")
    faltan = df["fecha"].isna()
    if faltan.any():   # respaldo por si algún registro trae otro formato
        df.loc[faltan, "fecha"] = pd.to_datetime(fecha[faltan], dayfirst=True, errors="coerce", format="mixed")
    df["magnitud"] = pd.to_numeric(crudo["Magnitud"], errors="coerce")       # "no calculable" → NaN
    df["latitud"] = pd.to_numeric(crudo["Latitud"], errors="coerce")
    df["longitud"] = pd.to_numeric(crudo["Longitud"], errors="coerce")
    df["profundidad_km"] = pd.to_numeric(crudo["Profundidad"], errors="coerce")
    df["referencia"] = crudo["Referencia de localizacion"].fillna("").str.strip()
    df["estatus"] = crudo["Estatus"].fillna("").str.strip().str.lower()

    partes = df["referencia"].str.extract(r"^\s*(\d+)\s*km al\s+([A-ZÑ]+)\s+de\s+(.+?)\s*,\s*([A-Z .]+?)\s*$")
    df["distancia_km"] = pd.to_numeric(partes[0], errors="coerce")
    df["direccion"] = partes[1]
    df["ciudad_ref"] = partes[2].str.title()
    abrev = partes[3].str.replace(".", "", regex=False).str.strip()
    df["estado"] = abrev.map(ESTADOS)
    df["region"] = df["estado"].map(ESTADO_A_REGION).fillna("Fuera de México")
    df.loc[df["estado"].isna(), "estado"] = "Otro (" + abrev.fillna("s/d") + ")"

    df = df.dropna(subset=["fecha", "magnitud", "latitud", "longitud", "profundidad_km"])
    df["anio"] = df["fecha"].dt.year
    df["decada"] = (df["anio"] // 10 * 10).astype(int).astype(str) + "s"
    df["mes"] = df["fecha"].dt.month
    df["clase_magnitud"] = clase_magnitud(df["magnitud"])
    df["clase_profundidad"] = pd.cut(df["profundidad_km"], [-np.inf, 70, 300, np.inf], right=False,
                                     labels=ORDEN_PROFUNDIDAD)
    return df.reset_index(drop=True)


def cargar_datos():
    ruta = buscar_csv()
    return limpiar(leer_csv(ruta)), ruta


def _texto_evento(fila):
    return (f"M{fila['magnitud']:.1f} · {fila['fecha']:%d/%m/%Y}<br>"
            f"{fila['referencia'].replace(' de ', '<br>de ', 1)}")



def g01_mapa(df):
    """Mapa de epicentros M≥4.5: color = profundidad (secuencial), tamaño = magnitud."""
    datos = df[df["magnitud"] >= 4.5].copy()
    if len(datos) > 8000:   # mantiene ligera la gráfica sin perder los sismos grandes
        datos = pd.concat([datos[datos["magnitud"] >= 6],
                           datos[datos["magnitud"] < 6].sample(8000, random_state=1)])
    datos["tamano"] = (datos["magnitud"] - 4) ** 2
    datos = datos.sort_values("magnitud")
    fig = px.scatter_geo(
        datos, lat="latitud", lon="longitud", color="profundidad_km", size="tamano", size_max=22,
        color_continuous_scale=SECUENCIAL, range_color=[0, 200], hover_name="referencia",
        hover_data={"magnitud": ":.1f", "profundidad_km": ":.0f", "fecha": "|%d/%m/%Y",
                    "tamano": False, "latitud": False, "longitud": False},
        labels={"profundidad_km": "Profundidad (km)", "magnitud": "Magnitud", "fecha": "Fecha"},
    )
    fig.update_traces(marker=dict(line=dict(width=0.4, color=CONTORNO), opacity=0.8))
    fig.update_geos(projection_type="mercator", lataxis_range=[12, 33.5], lonaxis_range=[-118, -86],
                    showcountries=True, countrycolor=GRIS, showcoastlines=True, coastlinecolor=GRIS,
                    showland=True, landcolor="#F3F4F6", showocean=True, oceancolor="#EAF3F6",
                    showlakes=False, resolution=50)
    mayor = datos.loc[datos["magnitud"].idxmax()]
    fig.add_annotation(x=0, y=0, xref="paper", yref="paper", xanchor="left", yanchor="bottom", showarrow=False,
                       text=f"Mayor sismo del periodo: {_texto_evento(mayor)}", align="left",
                       bgcolor="rgba(255,255,255,0.9)", bordercolor=GRIS, font=dict(size=11))
    fig.update_layout(title=titulo("¿Dónde tiembla en México?",
                                   "Epicentros de sismos de magnitud ≥ 4.5; el color indica la profundidad y el tamaño la magnitud"),
                      height=620, coloraxis_colorbar=dict(title="Prof. (km)", ticksuffix=" km"))
    return fig


def g02_serie_anual(df):
    """Sismos registrados por año (todos vs M≥4), escala log + anotaciones (complementario)."""
    todos = df.groupby("anio").size()
    fuertes = df[df["magnitud"] >= 4].groupby("anio").size().reindex(todos.index, fill_value=0)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=todos.index, y=todos.values, name="Todos los sismos", mode="lines",
                             line=dict(color=COMPLEMENTARIO[0], width=3),
                             hovertemplate="%{x}: <b>%{y:,}</b> sismos<extra>Todos</extra>"))
    fig.add_trace(go.Scatter(x=fuertes.index, y=fuertes.replace(0, np.nan).values, name="Magnitud ≥ 4",
                             mode="lines", line=dict(color=COMPLEMENTARIO[1], width=3),
                             hovertemplate="%{x}: <b>%{y:,}</b> sismos M≥4<extra>M ≥ 4</extra>"))
    for _, ev in df.nlargest(3, "magnitud").iterrows():
        y = todos.get(ev["anio"], 1)
        fig.add_annotation(x=ev["anio"], y=np.log10(y), text=f"M{ev['magnitud']:.1f}<br>{ev['fecha']:%d/%m/%Y}",
                           showarrow=True, arrowhead=2, arrowcolor=TEXTO, ax=-45, ay=-55,
                           bgcolor="white", bordercolor=GRIS, font=dict(size=11))
    fig.update_yaxes(type="log", title="Sismos registrados por año (escala log)")
    fig.update_xaxes(title="Año")
    fig.update_layout(title=titulo("Cada vez se registran más sismos",
                                   "Número de sismos por año en el catálogo del SSN; las flechas marcan los 3 de mayor magnitud"),
                      hovermode="x unified", height=520, legend=dict(x=0.02, y=0.98))
    return fig


def g03_gutenberg_richter(df):
    """Frecuencia por magnitud (ley de Gutenberg-Richter), escala log (monocromático)."""
    conteo = df["magnitud"].round(1).value_counts().sort_index()
    moda = conteo.idxmax()
    colores = [MONOCROMATICO[3] if m == moda else (MONOCROMATICO[2] if m > moda else MONOCROMATICO[1])
               for m in conteo.index]
    fig = go.Figure(go.Bar(x=conteo.index, y=conteo.values, marker=dict(color=colores, line=dict(width=0)),
                           hovertemplate="Magnitud %{x:.1f}: <b>%{y:,}</b> sismos<extra></extra>"))
    tramo = conteo[(conteo.index >= moda) & (conteo.index <= 6.5) & (conteo > 0)]
    if len(tramo) > 3:
        pendiente, ordenada = np.polyfit(tramo.index, np.log10(tramo.values), 1)
        xs = np.array([moda, 6.5])
        fig.add_trace(go.Scatter(x=xs, y=10 ** (ordenada + pendiente * xs), mode="lines", name="Ajuste lineal",
                                 line=dict(color=TEXTO, dash="dash", width=2), hoverinfo="skip"))
        fig.add_annotation(x=5.4, y=ordenada + pendiente * 5.4, text=f"Pendiente ≈ {pendiente:.2f}<br>(valor b ≈ {-pendiente:.2f})",
                           showarrow=True, arrowhead=2, ax=60, ay=-40, bgcolor="white", bordercolor=GRIS)
    fig.add_annotation(x=moda, y=np.log10(conteo.max()), text=f"Moda: M{moda:.1f}<br>(magnitud de completitud aprox.)",
                       showarrow=True, arrowhead=2, ax=-110, ay=-10, bgcolor="white", bordercolor=GRIS)
    fig.update_yaxes(type="log", title="Número de sismos (escala log)")
    fig.update_xaxes(title="Magnitud", dtick=0.5)
    fig.update_layout(title=titulo("Ley de Gutenberg-Richter: los sismos grandes son raros",
                                   "Sismos por magnitud (intervalos de 0.1); a la derecha de la moda la caída es casi lineal en escala log"),
                      showlegend=False, height=520, bargap=0.05)
    return fig


def g04_profundidad_rug(df):
    """Histograma de profundidad de sismos M≥5.5 con rug, por clase de profundidad (triádico)."""
    datos = df[df["magnitud"] >= 5.5]
    fig = px.histogram(datos, x="profundidad_km", color="clase_profundidad", marginal="rug", nbins=70,
                       color_discrete_map=COLOR_PROFUNDIDAD,
                       category_orders={"clase_profundidad": ORDEN_PROFUNDIDAD},
                       labels={"profundidad_km": "Profundidad (km)", "clase_profundidad": "Clase de profundidad"})
    fig.update_traces(marker_line=dict(width=0.6, color=CONTORNO), selector=dict(type="histogram"))
    fig.update_yaxes(title="Número de sismos", row=1, col=1)
    fijos = (datos["profundidad_km"] == 33).sum()
    if fijos:
        fig.add_annotation(x=33, y=1, yref="y domain", text=f"{fijos} sismos con profundidad<br>exactamente 33 km (valor fijado)",
                           showarrow=True, arrowhead=2, ax=90, ay=-10, bgcolor="white", bordercolor=GRIS)
    fig.update_layout(title=titulo("¿A qué profundidad ocurren los sismos fuertes?",
                                   f"Sismos de magnitud ≥ 5.5 (n = {len(datos):,}); cada raya del rug superior es un sismo"),
                      height=540, bargap=0.05, legend=dict(x=0.65, y=0.75))
    return fig


def g05_estados(df):
    """Top 15 estados por número de sismos, color por región (tetrádico)."""
    tabla = (df[~df["estado"].str.startswith("Otro")].groupby(["estado", "region"]).size()
             .reset_index(name="sismos").nlargest(15, "sismos"))
    tabla["porcentaje"] = tabla["sismos"] / len(df)
    fig = px.bar(tabla, x="sismos", y="estado", color="region", orientation="h", text="sismos",
                 color_discrete_map=COLOR_REGION, category_orders={"region": ORDEN_REGIONES},
                 custom_data=["porcentaje"],
                 labels={"sismos": "Número de sismos", "estado": "", "region": "Región"})
    fig.update_traces(texttemplate="%{text:,}", textposition="outside", cliponaxis=False,
                      marker_line=dict(width=0.6, color=CONTORNO),
                      hovertemplate="<b>%{y}</b><br>%{x:,} sismos (%{customdata[0]:.1%} del total)<extra></extra>")
    fig.update_yaxes(categoryorder="total ascending")
    fig.update_layout(title=titulo("Los estados con más sismos",
                                   "Sismos por estado de referencia del epicentro (15 estados con más registros)"),
                      height=560, legend=dict(x=0.62, y=0.1))
    return fig


def g06_mapa_calor(df):
    """Década × clase de magnitud, color en escala log (secuencial)."""
    tabla = (df.groupby(["decada", "clase_magnitud"], observed=False).size()
             .unstack(fill_value=0).reindex(columns=ORDEN_MAGNITUD, fill_value=0))
    z = np.log10(tabla.values + 1)
    texto = [[f"{v:,}" if v else "" for v in fila] for fila in tabla.values]
    fig = go.Figure(go.Heatmap(
        z=z, x=list(tabla.columns), y=list(tabla.index), text=texto, texttemplate="%{text}", textfont=dict(size=11),
        customdata=tabla.values, colorscale=SECUENCIAL, xgap=2, ygap=2,
        colorbar=dict(title="Sismos", tickvals=[0, 1, 2, 3, 4, 5], ticktext=["0", "10", "100", "1 mil", "10 mil", "100 mil"]),
        hovertemplate="Década %{y} · %{x}<br><b>%{customdata:,}</b> sismos<extra></extra>"))
    fig.add_annotation(x=ORDEN_MAGNITUD[1], y=tabla.index[0], text="Antes casi no se<br>detectaban sismos pequeños",
                       showarrow=True, arrowhead=2, ax=120, ay=10, bgcolor="white", bordercolor=GRIS)
    fig.update_yaxes(title="Década", autorange="reversed")
    fig.update_xaxes(title="Clase de magnitud", side="top")
    fig.update_layout(title=titulo("Qué sismos se registraban en cada década",
                                   "Número de sismos por década y clase de magnitud (color en escala logarítmica)"),
                      height=600, margin=dict(t=130))
    return fig


def g07_treemap(df):
    """Región → estado: tamaño = número de sismos, color = magnitud media (divergente)."""
    tabla = df.groupby(["region", "estado"]).agg(sismos=("magnitud", "size"),
                                                 magnitud_media=("magnitud", "mean")).reset_index()
    media = df["magnitud"].mean()
    fig = px.treemap(tabla, path=[px.Constant("México"), "region", "estado"], values="sismos",
                     color="magnitud_media", color_continuous_scale=DIVERGENTE, color_continuous_midpoint=media,
                     hover_data={"magnitud_media": ":.2f"},
                     labels={"magnitud_media": "Magnitud media", "sismos": "Sismos"})
    fig.update_traces(texttemplate="<b>%{label}</b><br>%{value:,} sismos<br>%{percentRoot:.1%} del total",
                      marker=dict(line=dict(color="white", width=1.5)), root_color="#F9FAFB")
    fig.update_layout(title=titulo("Mucho no significa fuerte",
                                   f"Área = número de sismos; color = magnitud media (gris = promedio nacional, M {media:.2f})"),
                      height=620, margin=dict(t=100, l=10, r=10, b=10),
                      coloraxis_colorbar=dict(title="M media"))
    return fig


def g08_magnitud_profundidad(df):
    """Magnitud vs profundidad (M≥4.5) con marginales, color y símbolo por región (tetrádico)."""
    datos = df[df["magnitud"] >= 4.5]
    if len(datos) > 6000:
        datos = pd.concat([datos[datos["magnitud"] >= 6], datos[datos["magnitud"] < 6].sample(6000, random_state=2)])
    fig = px.scatter(datos, x="magnitud", y="profundidad_km", color="region", symbol="region",
                     color_discrete_map=COLOR_REGION, symbol_map=SIMBOLO_REGION,
                     category_orders={"region": ORDEN_REGIONES}, opacity=0.7,
                     marginal_x="histogram", marginal_y="box", hover_name="referencia",
                     hover_data={"fecha": "|%d/%m/%Y", "region": False},
                     labels={"magnitud": "Magnitud", "profundidad_km": "Profundidad (km)", "region": "Región"})
    fig.update_traces(marker=dict(size=6, line=dict(width=0.4, color=CONTORNO)), selector=dict(type="scatter"))
    fig.update_layout(yaxis_autorange="reversed")
    mayor = datos.loc[datos["magnitud"].idxmax()]
    fig.add_annotation(x=mayor["magnitud"], y=mayor["profundidad_km"], text=_texto_evento(mayor),
                       showarrow=True, arrowhead=2, ax=-90, ay=50, bgcolor="white", bordercolor=GRIS, font=dict(size=11))
    fig.update_layout(title=titulo("Magnitud contra profundidad",
                                   "Sismos M ≥ 4.5; profundidad hacia abajo, como bajo el suelo. Marginales: distribución de cada eje"),
                      height=640)
    return fig


def g09_rosa_direcciones(df):
    """Rosa polar: dirección del epicentro respecto a la ciudad de referencia, por clase de magnitud (análogo)."""
    datos = df.dropna(subset=["direccion"])
    datos = datos[datos["direccion"].isin(DIRECCIONES)]
    tabla = (datos.groupby(["direccion", "clase_magnitud"], observed=False).size()
             .unstack(fill_value=0).reindex(index=DIRECCIONES, columns=ORDEN_MAGNITUD, fill_value=0))
    fig = go.Figure()
    for clase, color in zip(ORDEN_MAGNITUD, ANALOGO):
        fig.add_trace(go.Barpolar(r=tabla[clase].values, theta=[ABREV_DIR[d] for d in DIRECCIONES], name=clase,
                                  marker=dict(color=color, line=dict(color="white", width=0.5)),
                                  hovertemplate="%{theta} · " + clase + "<br><b>%{r:,}</b> sismos<extra></extra>"))
    principal = tabla.sum(axis=1).idxmax()
    fig.add_annotation(x=0.5, y=-0.12, xref="paper", yref="paper", showarrow=False,
                       text=f"Dirección más frecuente: <b>{principal}</b> "
                            f"({tabla.sum(axis=1)[principal] / tabla.values.sum():.0%} de los sismos)")
    fig.update_layout(title=titulo("¿Hacia dónde de la ciudad de referencia está el epicentro?",
                                   "Sismos según la dirección del epicentro respecto a la población más cercana del reporte del SSN"),
                      polar=dict(angularaxis=dict(direction="clockwise", rotation=90, gridcolor=REJILLA),
                                 radialaxis=dict(gridcolor=REJILLA, tickformat=",")),
                      barmode="stack", height=620, legend=dict(title="Clase de magnitud"))
    return fig


def g10_meses(df):
    """% de sismos por mes: todos vs M≥6 (complementario) + línea de reparto uniforme."""
    pct_todos = df["mes"].value_counts(normalize=True).reindex(range(1, 13), fill_value=0)
    fuertes = df[df["magnitud"] >= 6]
    pct_fuertes = fuertes["mes"].value_counts(normalize=True).reindex(range(1, 13), fill_value=0)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=MESES, y=pct_todos.values, name="Todos los sismos", marker_color=COMPLEMENTARIO[0],
                         hovertemplate="%{x}: <b>%{y:.1%}</b> de todos los sismos<extra></extra>"))
    fig.add_trace(go.Bar(x=MESES, y=pct_fuertes.values, name=f"Magnitud ≥ 6 (n = {len(fuertes)})",
                         marker_color=COMPLEMENTARIO[1],
                         hovertemplate="%{x}: <b>%{y:.1%}</b> de los sismos M≥6<extra></extra>"))
    fig.add_hline(y=1 / 12, line=dict(color=TEXTO, dash="dot"),
                  annotation_text="Reparto uniforme (8.3 %)", annotation_position="top left")
    sep_2017 = ((df["anio"] == 2017) & (df["mes"] == 9)).sum()
    fig.add_annotation(x="Sep", y=pct_todos[9], text=f"Septiembre de 2017 aporta<br>{sep_2017:,} sismos (réplicas)",
                       showarrow=True, arrowhead=2, ax=-80, ay=-50, bgcolor="white", bordercolor=GRIS)
    fig.update_yaxes(title="Porcentaje del total del grupo", tickformat=".0%")
    fig.update_layout(title=titulo("¿Septiembre, el mes de los sismos?",
                                   "Porcentaje de sismos que ocurre en cada mes: todos los registros vs. sismos fuertes"),
                      barmode="group", bargap=0.2, height=520, legend=dict(x=0.02, y=0.98))
    return fig


GRAFICAS = {
    "g01": g01_mapa, "g02": g02_serie_anual, "g03": g03_gutenberg_richter, "g04": g04_profundidad_rug,
    "g05": g05_estados, "g06": g06_mapa_calor, "g07": g07_treemap, "g08": g08_magnitud_profundidad,
    "g09": g09_rosa_direcciones, "g10": g10_meses,
}

AUTOR = "Sebastian Acosta"

DESCRIPCION_DATASET = """
**Dataset:** [SSN-UNAM-Earthquakes-1925-2023](https://www.kaggle.com/datasets/johnr0s/ssn-unam-sismos-1925-2023) (Kaggle, publicado por John Rosales)

Es el **catálogo oficial de sismos del Servicio Sismológico Nacional (SSN)**, que opera el Instituto de Geofísica de la UNAM. Tiene 288,206 registros, desde 1925 hasta el 22 de septiembre de 2023. Cada registro incluye fecha y hora (UTC y local), magnitud, latitud, longitud, profundidad, una referencia geográfica del epicentro (p. ej. *"43 km al NORTE de HUETAMO, MICH"*) y el estatus de revisión.

**Por qué es original:** no es un dataset sintético ni de tutorial. Son mediciones instrumentales reales de la red sismológica mexicana. En Kaggle casi no se ha trabajado: al momento de elegirlo tenía 361 descargas y solo 2 notebooks públicos.

**Por qué es relevante:** México está entre los países con más actividad sísmica del mundo y la mayor parte de su población vive en zonas de peligro sísmico. Los sismos del 19 de septiembre de 1985 y de 2017 marcaron a varias generaciones. Entender dónde, a qué profundidad y con qué frecuencia tiembla es útil para la protección civil y ayuda a desmentir mitos como el de que *"septiembre es el mes de los sismos"*.
"""

VARIABLES = [
    ("fecha", "Fecha y hora", "Fecha y hora local del sismo"),
    ("magnitud", "Numérica", "Magnitud reportada por el SSN"),
    ("latitud / longitud", "Numérica", "Ubicación del epicentro"),
    ("profundidad_km", "Numérica", "Profundidad del hipocentro (km)"),
    ("distancia_km", "Numérica (derivada)", "Distancia del epicentro a la población de referencia"),
    ("estado / region", "Categórica (derivada)", "Estado de la referencia y región geográfica"),
    ("direccion", "Categórica (derivada)", "Dirección del epicentro respecto a la población (N, NE, …)"),
    ("clase_magnitud", "Ordinal (derivada)", "Micro, Menor, Ligero, Moderado, Fuerte, Mayor"),
    ("clase_profundidad", "Ordinal (derivada)", "Somero (<70 km), Intermedio (70–300 km), Profundo (>300 km)"),
    ("decada / mes", "Ordinal (derivada)", "Década y mes del sismo"),
]

ESQUEMAS = """
Todos los esquemas parten de un **color base naranja lava `#E35B35`** (tono H = 13°), elegido porque el tema son los sismos del Cinturón de Fuego del Pacífico. Los demás colores se obtienen girando ese tono en el círculo cromático (modelo HLS) y variando la luminosidad:

| Esquema | Colores | Uso en el proyecto | Por qué es adecuado |
|---|---|---|---|
| **Secuencial "lava"** | amarillo → naranja → vino | Profundidad en el mapa (1) y conteos en el mapa de calor (6) | Variables cuantitativas ordenadas: más oscuro = más profundo o más sismos |
| **Complementario** | naranja #E35B35 vs. azul petróleo #1783A1 | "Todos los sismos" vs. "sismos fuertes" (2 y 10) | Dos grupos que se comparan: los tonos opuestos (180°) dan el máximo contraste |
| **Monocromático** | 5 luminosidades del naranja | Frecuencia por magnitud (3) | Una sola variable: el tono más oscuro resalta la moda y el más claro la zona incompleta del catálogo |
| **Triádico** | naranja, verde, índigo (120°) | Clases de profundidad (4) | Tres categorías bien diferenciadas; además se distinguen por luminosidad (claro/medio/oscuro) |
| **Tetrádico** | naranja, azul petróleo, lila, verde claro | Regiones geográficas (5 y 8) | Cuatro categorías nominales sin orden; en la dispersión se refuerza con símbolos distintos |
| **Divergente** | azul ← gris → naranja | Magnitud media por estado vs. promedio nacional (7) | Hay un punto medio con significado (el promedio): azul = menor, naranja = mayor |
| **Análogo** | amarillo → naranja → rojo → vino | Clases de magnitud en la rosa polar (9) | Categorías ordenadas y contiguas: los tonos vecinos se oscurecen conforme aumenta la magnitud |

**Accesibilidad:** las combinaciones se revisaron con simulación de deuteranopía, protanopía y tritanopía. Los colores claros llevan contorno oscuro para no perderse sobre el fondo blanco, y donde el color podría no bastar se agregó otra codificación: símbolo, posición o etiqueta.
"""

DESCRIPCIONES = {
    "g01": {
        "nombre": "1 · Mapa de epicentros",
        "que": "Mapa con los epicentros de los sismos de magnitud ≥ 4.5. El **tamaño** del punto indica la magnitud y el **color** la profundidad (amarillo = superficial, vino = profundo). Al pasar el cursor se ven la referencia, la fecha, la magnitud y la profundidad. La anotación identifica el sismo más fuerte del periodo.",
        "conclusion": "La sismicidad no se reparte de forma uniforme. Se concentra en la costa del Pacífico, de Jalisco a Chiapas, donde la placa de Cocos se hunde bajo la placa Norteamericana, y en el Golfo de California. Los sismos de la costa son superficiales y se vuelven más profundos tierra adentro (puntos más oscuros en Oaxaca, Puebla y Chiapas). Eso refleja la placa que desciende bajo el continente.",
        "color": "Escala **secuencial lava** porque la profundidad es continua y ordenada.",
    },
    "g02": {
        "nombre": "2 · Sismos registrados por año",
        "que": "Número de sismos por año (escala logarítmica) para todo el catálogo y solo para magnitud ≥ 4. Las flechas señalan los tres sismos de mayor magnitud. El cursor muestra los dos valores de cada año a la vez.",
        "conclusion": "El número de sismos registrados crece varios órdenes de magnitud a lo largo del siglo. Eso no significa que ahora tiemble más: refleja la **expansión de la red de sismógrafos**, que cada vez detecta sismos más pequeños. La curva de M ≥ 4 es mucho más estable. Los picos de algunos años coinciden con grandes sismos y sus miles de réplicas.",
        "color": "Esquema **complementario** para contrastar dos series: el total (naranja) y los sismos de M ≥ 4 (azul petróleo).",
    },
    "g03": {
        "nombre": "3 · Ley de Gutenberg-Richter",
        "que": "Cuántos sismos hay de cada magnitud, en intervalos de 0.1 y escala logarítmica. La línea punteada es un ajuste lineal a la derecha de la moda.",
        "conclusion": "A partir de la moda (la **magnitud de completitud**: el catálogo registra casi todos los sismos por encima de ella), el número de sismos cae de forma casi lineal en escala logarítmica. Es la ley de Gutenberg-Richter: por cada sismo de magnitud 6 hay decenas de magnitud 5 y cientos de magnitud 4. A la izquierda de la moda la curva baja porque la red no alcanza a detectar todos los sismos pequeños, no porque ocurran menos.",
        "color": "Esquema **monocromático**: un solo naranja en distintas luminosidades. El tono oscuro marca la moda y el claro la zona donde el catálogo está incompleto.",
    },
    "g04": {
        "nombre": "4 · Profundidad de los sismos fuertes (con rug)",
        "que": "Histograma de la profundidad de los sismos de magnitud ≥ 5.5, por clase de profundidad. El **rug** superior dibuja una raya por cada sismo, así que se ven los valores individuales que el histograma agrupa.",
        "conclusion": "La mayoría de los sismos fuertes son **someros** (menos de 70 km), pero hay un grupo importante de profundidad **intermedia** (70–200 km): sismos que ocurren dentro de la placa que se hunde bajo el continente. El rug revela además una acumulación artificial en **33 km**, la profundidad que los catálogos antiguos asignaban por convención cuando no podían calcularla.",
        "color": "Esquema **triádico** para las tres clases de profundidad. Además de cambiar de tono, cambian de luminosidad (claro, medio, oscuro), así que se distinguen también con daltonismo.",
    },
    "g05": {
        "nombre": "5 · Estados con más sismos",
        "que": "Los 15 estados con más sismos registrados, según el estado que aparece en la referencia del epicentro, coloreados por región geográfica.",
        "conclusion": "Los primeros lugares los ocupan estados del **Pacífico Sur**: Oaxaca, Chiapas y Guerrero concentran la mayor parte de los registros del país. En la costa de estos estados está la zona de subducción más activa. Los estados del Noroeste aparecen por la actividad del Golfo de California y de la frontera con California.",
        "color": "Esquema **tetrádico**: cuatro tonos equidistantes para cuatro regiones sin orden. Los mismos colores se usan en la gráfica 8.",
    },
    "g06": {
        "nombre": "6 · Mapa de calor: década × magnitud",
        "que": "Número de sismos por década y clase de magnitud. El color está en escala logarítmica y cada celda muestra el conteo exacto.",
        "conclusion": "En las primeras décadas solo se registraban sismos **moderados o mayores**. Las columnas de magnitudes pequeñas se llenan conforme avanza el tiempo. La parte inferior derecha (sismos fuertes) cambia mucho menos entre décadas. Al comparar épocas hay que tener en cuenta que **el catálogo no es homogéneo**: lo que cambió fue la capacidad de detección.",
        "color": "Escala **secuencial lava** porque el conteo es una magnitud ordenada. La escala logarítmica permite ver a la vez celdas con 10 y con 100,000 sismos.",
    },
    "g07": {
        "nombre": "7 · Treemap: región → estado",
        "que": "Cada rectángulo es un estado agrupado en su región. El **área** es el número de sismos y el **color** la magnitud media comparada con el promedio nacional. Se puede hacer clic en una región para acercarse.",
        "conclusion": "La región Pacífico Sur ocupa la mayor parte del área: ahí ocurre la mayoría de los sismos. Pero **más sismos no significa sismos más fuertes en promedio**. Los estados con pocos registros pueden tener una magnitud media más alta (naranja), porque ahí la red solo alcanza a detectar los eventos grandes.",
        "color": "Escala **divergente** centrada en la magnitud media nacional. Azul = por debajo del promedio, gris = en el promedio, naranja = por encima. El punto medio tiene un significado claro.",
    },
    "g08": {
        "nombre": "8 · Magnitud vs. profundidad",
        "que": "Dispersión de los sismos M ≥ 4.5: magnitud en el eje X y profundidad hacia abajo en el eje Y, como bajo el suelo. Arriba, un histograma de magnitudes; a la derecha, cajas de profundidad por región. Color y símbolo indican la región.",
        "conclusion": "No hay una relación lineal fuerte entre magnitud y profundidad. Los sismos más grandes se concentran en los primeros ~60 km, en el contacto entre placas. Los sismos intermedios del Pacífico Sur y del Centro forman una nube aparte entre 60 y 200 km. Las cajas muestran que el Noroeste tiene los sismos más superficiales.",
        "color": "Esquema **tetrádico** de regiones, igual que en la gráfica 5. Cada región tiene también un **símbolo** distinto, así que la gráfica se lee aunque no se distingan los colores.",
    },
    "g09": {
        "nombre": "9 · Rosa de direcciones",
        "que": "Gráfico polar con la dirección del epicentro respecto a la población de referencia del reporte (\"X km al SUROESTE de …\"), apilado por clase de magnitud.",
        "conclusion": "Las direcciones no se reparten por igual (la anotación indica la más frecuente). Suelen predominar las componentes hacia el sur, el mar, porque muchos epicentros están frente a la costa del Pacífico y el SSN los refiere a la población costera más cercana. Es un patrón geográfico, no una dirección preferente de los sismos.",
        "color": "Esquema **análogo** (amarillo → naranja → rojo → vino) para las clases de magnitud. Son categorías ordenadas y contiguas, así que los tonos vecinos que se oscurecen transmiten \"más intenso\".",
    },
    "g10": {
        "nombre": "10 · ¿Septiembre, el mes de los sismos?",
        "que": "Porcentaje de sismos que ocurre en cada mes, para todo el catálogo y solo para los de magnitud ≥ 6. La línea punteada marca el 8.3 % que le tocaría a cada mes si el reparto fuera uniforme.",
        "conclusion": "Si septiembre destaca en el total, es por eventos puntuales como la secuencia de réplicas de septiembre de 2017 (la anotación muestra cuántos sismos aporta), no por un efecto del calendario. En los sismos **fuertes** no hay un mes que domine de forma sistemática: los sismos no dependen de la estación del año. Que el 19 de septiembre se repita es una coincidencia.",
        "color": "Esquema **complementario**, el mismo de la gráfica 2: naranja para todos los sismos y azul petróleo para los fuertes.",
    },
}


def markdown_grafica(clave):
    d = DESCRIPCIONES[clave]
    return (f"**¿Qué se muestra?** {d['que']}\n\n"
            f"**Conclusión.** {d['conclusion']}\n\n"
            f"**Color.** {d['color']}")


from dash import Dash, dcc, html, Input, Output

print("Cargando el catálogo del SSN…")
DF, RUTA = cargar_datos()
print(f"{len(DF):,} sismos cargados desde {RUTA}")


print("Generando las gráficas…")
FIGURAS = {clave: funcion(DF) for clave, funcion in GRAFICAS.items()}

app = Dash(__name__, title="Sismos en México · SSN-UNAM")

ESTILO_TARJETA = {"background": "white", "borderRadius": "10px", "padding": "18px 22px",
                  "boxShadow": "0 1px 4px rgba(0,0,0,0.08)", "marginBottom": "18px"}

app.layout = html.Div(style={"fontFamily": "Inter, Segoe UI, Arial, sans-serif", "background": "#F9FAFB",
                             "minHeight": "100vh", "padding": "24px 40px", "color": TEXTO}, children=[
    html.Div(style={"borderLeft": f"10px solid {COLOR_BASE}", "paddingLeft": "18px", "marginBottom": "18px"}, children=[
        html.H1("Sismos en México, 1925–2023", style={"margin": "0", "fontSize": "34px"}),
        dcc.Markdown(
            f"**Autor:** {AUTOR}  \n"
            f"Datos: catálogo del Servicio Sismológico Nacional (UNAM) · [dataset en Kaggle]({KAGGLE_URL}) · "
            f"{len(DF):,} sismos con magnitud y ubicación",
            style={"color": TEXTO_SUAVE, "marginTop": "6px"}),
    ]),
    html.Div(style=ESTILO_TARJETA, children=[
        html.Label("Selecciona una gráfica:", style={"fontWeight": "600", "marginBottom": "6px", "display": "block"}),
        dcc.Dropdown(
            id="selector-grafica",
            options=[{"label": DESCRIPCIONES[c]["nombre"], "value": c} for c in GRAFICAS],
            value="g01", clearable=False, style={"maxWidth": "520px"}),
    ]),
    html.Div(style=ESTILO_TARJETA, children=[
        html.H2(id="titulo-grafica", style={"marginTop": "0", "color": COLOR_BASE}),
        dcc.Graph(id="grafica", config={"displaylogo": False}),
        dcc.Markdown(id="descripcion-grafica", style={"fontSize": "15px", "lineHeight": "1.55"}),
    ]),
])


@app.callback(
    Output("titulo-grafica", "children"),
    Output("grafica", "figure"),
    Output("descripcion-grafica", "children"),
    Input("selector-grafica", "value"),
)
def actualizar(clave):
    return DESCRIPCIONES[clave]["nombre"], FIGURAS[clave], markdown_grafica(clave)


if __name__ == "__main__":
    app.run(debug=False)
