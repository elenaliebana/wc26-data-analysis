"""Bloque 4 - Mundial 2026"""

import os
import pandas as pd
import requests
import plotly.express as px
import streamlit as st
import re
import time

st.set_page_config(page_title="Mundial 2026", layout="wide")
st.title("Mundial 2026: Bloque 4")

# =====================================================================
# PARTE 1 
# =====================================================================

TOKEN = "ae376115d8994dbdb72ff027c1970d86"
URL = "https://api.football-data.org/v4"
HEADERS = {"X-Auth-Token": TOKEN}

def descargar_mundial():
    """
    Jugadores del Mundial 2026 con football-data.org
    """

    if os.path.exists("datos_api_mundial.csv"): # Si ya me he descargado los datos antes, los leo del csv. Así no gasto llamadas de la API cada vez que ejecuto
        return pd.read_csv("datos_api_mundial.csv")

    # Pedimos las 48 selecciones
    r = requests.get(f"{URL}/competitions/WC/teams", headers=HEADERS, timeout=10)
    r.raise_for_status()
    datos = r.json()

    # El JSON viene anidado: una lista de selecciones y dentro de cada una su plantilla asi que con record_path="squad" saco una fila por jugador, y con meta me 
    # traigo el nombre de la selección para saber a qué equipo pertenece cada uno
    tabla = pd.json_normalize(
        datos["teams"],
        record_path="squad",
        meta=["name"],
        meta_prefix="seleccion_",)

    tabla = tabla.rename(columns={"seleccion_name": "seleccion"}) # cambio el nombre de la columna para que se entienda mejor
    tabla.to_csv("datos_api_mundial.csv", index=False)

    return tabla


LIGAS = {"PL": "Premier League", "PD": "La Liga", "BL1": "Bundesliga", "SA": "Serie A", "FL1": "Ligue 1"} # Nombres oficiales de las ligas
TEMPORADA = 2025 # uso la temporada 2025 porque es la que se está jugando justo antes del Mundial

def descargar_ligas():
    """Clubes de las 5 Grandes Ligas con football-data.org"""

    if os.path.exists("datos_api_ligas.csv"):
        return pd.read_csv("datos_api_ligas.csv")

    tablas = [] # una llamada por liga y voy guardando cada tabla en una lista
    for codigo, liga in LIGAS.items():
        r = requests.get(f"{URL}/competitions/{codigo}/teams", headers=HEADERS, params={"season": TEMPORADA}, timeout=10)
        r.raise_for_status()
        tabla = pd.json_normalize(r.json()["teams"])
        tabla["liga"] = liga # Añado una columna con el nombre de la liga para saber de cual viene cada club
        tablas.append(tabla)

    # Junto las 5 tablas en una sola y me quedo solo con las columnas que necesito
    tabla = pd.concat(tablas, ignore_index=True)
    tabla = tabla[["name", "shortName", "liga"]]
    tabla = tabla.rename(columns={"name": "club", "shortName": "club_corto"})
    tabla.to_csv("datos_api_ligas.csv", index=False)
    return tabla


def limpiar(nombre):
    """
    En la API, el nombre de los clubs es diferente al del excel de jugadores.
    Esta función deja el nombre de un club en minúsculas y sin FC, CF, puntos, guiones 
    ni números en ambos casos para que se puedan usar. Por ejemplo, la API dice 'Real Madrid CF'
    y el excel "Real Madrid". Para que coincidan, dejo los dos nombres en un formato común.
    """
    nombre = nombre.lower()
    nombre = re.sub(r"[.\-]", " ", nombre)
    nombre = re.sub(r"\b(fc|cf|c|f|club|de|ac|sc|ssc|afc|cd|ud|rc)\b", "", nombre)
    nombre = re.sub(r"\d+", "", nombre)
    return " ".join(nombre.split())

def parte1():

    # ---------------------------------------------------------------
    # Distribución de las fechas de nacimiento
    # --------------------------------------------------------------- 

    st.header("Jugadores y ligas")

    mundial = descargar_mundial()
    mundial = mundial[mundial["position"] != "Coach"].copy() # La la API incluye también a los entrenadores, que no son jugadores
    mundial["mes_nacimiento"] = pd.to_datetime(mundial["dateOfBirth"]).dt.month

    st.subheader("Mes de nacimiento")
    meses = {1: "Ene", 2: "Feb", 3: "Mar", 4: "Abr", 5: "May", 6: "Jun", 7: "Jul", 8: "Ago", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dic"}

    por_mes = mundial.groupby("mes_nacimiento").size().reset_index(name="jugadores") # nº de jugadores por mes
    por_mes["nombre_mes"] = por_mes["mes_nacimiento"].replace(meses) # Cambio el número del mes por su nombre para que el eje del gráfico se lea mejor

    # Creo una columna que divide el año en dos mitades, para colorear las barras y ver bien si hay más nacidos en el primer semestre
    por_mes["periodo"] = "Jul-Dic"
    por_mes.loc[por_mes["mes_nacimiento"] <= 6, "periodo"] = "Ene-Jun"

    # Gráfico de barras: un mes por barra, con el número de jugadores encima
    fig = px.bar(por_mes, x="nombre_mes", y="jugadores", color="periodo", text="jugadores", template="plotly_white",
                color_discrete_map={"Ene-Jun": "#1f77b4", "Jul-Dic": "#aec7e8"},
                labels={"nombre_mes": "Mes de nacimiento", "jugadores": "Número de jugadores", "periodo": "Periodo"},
                title="Jugadores del Mundial 2026 por mes de nacimiento")

    # Para que quede mejor el gráfico, utilizamos las funciones que actualizan las lineas y la imagen.

    fig.update_traces(offsetgroup=None, alignmentgroup=None, textposition="outside") # Con offsetgroup y alignmentgroup a None se colocan las barras en el centro. El texto va fuera de la barra para que se lea mejor.
    fig.update_layout(bargap=0.2, yaxis_range=[0, por_mes["jugadores"].max() * 1.15]) # bargap es el hueco entre barras. En yaxis_range dejo un 15% de espacio por encima de la barra más alta para que no se corten los números
    st.plotly_chart(fig)

    primer_semestre = (mundial["mes_nacimiento"].dropna() <= 6).mean() * 100
    st.metric("Nacidos entre enero y junio", f"{primer_semestre:.1f}%")
    st.write("Conclusión: hay más jugadores nacidos en la primera mitad del año (enero a junio) que en la segunda. "
             "Esto coincide con el llamado efecto de la edad relativa: en las categorías inferiores, los que nacen a principio de año "
             "son algo más desarrollados que sus compañeros y tienen más opciones de llegar a la élite. "
             "No demuestra una causa, solo muestra que los datos van en esa dirección.")

    # ---------------------------------------------------------------
    # Jugadores en las 5 Grandes Ligas
    # ---------------------------------------------------------------

    st.subheader("Grandes Ligas")
    colores = {"La Liga": "#711010", "Premier League": "#2E7D32", "Ligue 1": "#144473", "Serie A": "#FBC02D", "Bundesliga": "#6A1B9A", "Otra": "#BDBDBD"}
    jugadores = pd.read_excel("jugadoresWC26.xlsx") # Aquí uso el excel con los clubes de cada jugador
    ligas = descargar_ligas()

    club_liga = {}
    for i in range(len(ligas)):
        club_liga[limpiar(ligas.loc[i, "club"])] = ligas.loc[i, "liga"] # Uso el nombre ya limpio para que luego coincida con el del excel

    # Limpio también los clubes del excel y busco su liga en el diccionario.
    # Si el club no está le pongo "Otra"
    jugadores["club_limpio"] = jugadores["club_jugador"].apply(limpiar)
    jugadores["liga"] = jugadores["club_limpio"].map(club_liga).fillna("Otra")

    # Jugadores en las 5 Grandes Ligas
    # Total de jugadores, y cuántos de ellos tienen una liga distinta de "Otra"
    total = len(jugadores)
    en_grandes = (jugadores["liga"] != "Otra").sum()
    st.metric("Jugadores en las 5 Grandes Ligas", f"{en_grandes / total * 100:.1f}%", help=f"{en_grandes} de {total} jugadores") # help añade un icono de ? para ver el total de jugadores
    # Ligas más representadas
    # Cuento los jugadores de cada liga y los ordeno de más a menos
    por_liga = jugadores.groupby("liga").size().reset_index(name="jugadores")
    por_liga = por_liga.sort_values("jugadores", ascending=False)

    # Gráfico de barras con el número de jugadores de cada liga.
    fig = px.bar(por_liga, x="liga", y="jugadores", text="jugadores", color="liga",
                 color_discrete_map=colores, template="plotly_white",
                 labels={"liga": "Liga", "jugadores": "Número de jugadores"},
                 title="Jugadores del Mundial 2026 por liga de su club")

    # Mismo arreglo de antes para que las barras salgan centradas y anchas
    fig.update_traces(offsetgroup=None, alignmentgroup=None, textposition="outside")
    fig.update_layout(showlegend=False, bargap=0.25, yaxis_range=[0, por_liga["jugadores"].max() * 1.15])
    st.plotly_chart(fig)

    st.write("Conclusión: la Premier League es la liga con más jugadores en el Mundial, seguida de la Bundesliga, la Ligue 1, La Liga y la Serie A. "
             "Aun así, la mayoría de los jugadores juega en ligas distintas a estas cinco.")

    # Distribución de cada selección entre las ligas
    # Esta vez agrupo por selección y liga. Así sé cuántos jugadores de cada selección juegan en cada liga
    por_seleccion = jugadores.groupby(["seleccion_nacional", "liga"]).size().reset_index(name="jugadores")
    fig = px.bar(por_seleccion, x="jugadores", y="seleccion_nacional", color="liga", orientation="h", height=1100,
                 color_discrete_map=colores, template="plotly_white",
                 category_orders={"liga": ["Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1", "Otra"]},
                 labels={"seleccion_nacional": "Selección", "jugadores": "Número de jugadores", "liga": "Liga"},
                 title="Distribución de los jugadores de cada selección por liga")
    
    fig.update_traces(offsetgroup=None, alignmentgroup=None)
    fig.update_yaxes(autorange="reversed", title_text="") # autorange="reversed" hace que las selecciones salgan por orden alfabético de arriba a abajo
    fig.update_layout(bargap=0.2, margin=dict(t=110),
                      legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0, title_text=""))
    st.plotly_chart(fig)
    st.write("Conclusión: selecciones como Inglaterra, Alemania o España tienen una gran parte de su plantilla en su propia liga, "
             "mientras que otras, como Arabia Saudí, Qatar, Irak, Irán o Panamá, tienen a casi todos sus jugadores en otras ligas.")

    # Comparación con los Mundiales anteriores
    # Los datos de 2018 y 2022 son los que daba el enunciado (jugadores totales y jugadore en las 5 Grandes Ligas). Los de 2026 son los que he calculado yo arriba
    mundiales = pd.DataFrame({"mundial": ["2018", "2022", "2026"],
                              "totales": [736, 831, total],
                              "grandes_ligas": [385, 417, en_grandes]})

    # Lo mismo pero con nombres más claros para el eje del gráfico
    mundiales = pd.DataFrame({"mundial": ["Rusia 2018", "Qatar 2022", "Norteamérica 2026"],
                              "totales": [736, 831, total],
                              "grandes_ligas": [385, 417, en_grandes]})

    mundiales["porcentaje"] = (mundiales["grandes_ligas"] / mundiales["totales"] * 100).round(1) # Paso a porcentaje porque los tres mundiales tienen un número distinto de jugadores, y así se pueden comparar bien
    fig = px.bar(mundiales, x="mundial", y="porcentaje", text="porcentaje", color="mundial",
                 color_discrete_sequence=["#1976D2", "#1976D2", "#9A1414"], template="plotly_white",
                 labels={"mundial": "Mundial", "porcentaje": "% en las 5 Grandes Ligas"},
                 title="% de jugadores en las 5 Grandes Ligas por Mundial")
    fig.update_traces(offsetgroup=None, alignmentgroup=None, texttemplate="%{text}%", textposition="outside")
    fig.update_layout(showlegend=False, bargap=0.45, yaxis_range=[0, 65])
    st.plotly_chart(fig)
    st.info(f"Conclusión: en 2026 solo el {en_grandes / total * 100:.1f}% de los jugadores juega en las 5 Grandes Ligas, frente al 52.3% de Rusia 2018 y el 50.2% de Qatar 2022. "
            "Una posible explicación es que con 48 selecciones en vez de 32 entran más equipos de países cuyos jugadores juegan sobre todo en otras ligas. "
            "Hay que tener en cuenta que los datos de 2018 y 2022 vienen del enunciado y los de 2026 los hemos calculado nosotros emparejando los nombres de los clubes, "
            "así que algún club podría haberse quedado en 'Otra' por escribirse distinto.")
parte1()
st.divider()

# =====================================================================
# PARTE 2 
# =====================================================================

# ------------------------------------------
# 1. Leer los estadios
# ------------------------------------------


def nombre_real(estadio):
    """Saca el nombre real del estadio, que va entre paréntesis (es el que usa OpenStreetMap)"""

    # Hay que sacar lo que está entre paréntesis con regex
    encontrado = re.search(r"\(([^)]+)\)", estadio)
    if encontrado:
        return encontrado.group(1)
    return estadio # si no hay paréntesis lo dejamos igual


def leer_estadios():
    """
    Lee partidosWC26.xlsx y se queda con los 16 estadios sin repetir, con su ciudad
    y su país. Guarda la lista en estadiosWC26.xlsx, que es el excel con nombres
    de estadios del que parte la consulta API luego.
    """
    partidos = pd.read_excel("partidosWC26.xlsx")
    estadios = partidos[["estadio", "ciudad_partido", "pais_partido"]].drop_duplicates()
    estadios = estadios.reset_index(drop=True)
    estadios["nombre_real"] = estadios["estadio"].apply(nombre_real)
    if not os.path.exists("estadiosWC26.xlsx"): # solo lo creamos la primera vez
        estadios.to_excel("estadiosWC26.xlsx", index=False) # Excel con los nombres de los estadios
    return estadios 


# ------------------------------------------
# 2. Consultar las coordenadas
# ------------------------------------------

# Para pasar de un nombre a coordenadas con Nominatim (buscador oficial de OSM)
URL_NOMINATIM = "https://nominatim.openstreetmap.org/search"
HEADERS_OSM = {"User-Agent": "wc26-data-analysis/1.0 (proyecto universitario ICAI)"} # identificarse
PAISES_OSM = {"USA": "us", "MEX": "mx", "CAN": "ca"}  # código del excel -> código de Nominatim

def buscar_coordenadas(texto, pais=None):
    """Consulta a Nominatim y devuelve el mejor resultado (None si no hay)"""
    
    params = {"q": texto, "format": "jsonv2", "limit": 5, "addressdetails": 1}
    if pais:
        params["countrycodes"] = PAISES_OSM.get(str(pais).upper()) # solo busca en se país

    r = requests.get(URL_NOMINATIM, params=params, headers=HEADERS_OSM, timeout=10)
    r.raise_for_status()
    time.sleep(1)  # esperamos 1 segundo entre consultas (Nominatim solo permite una consulta por segundo como máximo )
    resultados = r.json()

    if len(resultados) == 0:
        return None
    for resultado in resultados:  # elegimos mejor el que OSM tiene registrado como estadio
        if resultado.get("type") == "stadium":
            return resultado
    return resultados[0]


def coordenadas_estadios(excel="estadiosWC26.xlsx"):
    """
    Parte del excel con los nombres de estadios y añade su latitud y longitud.
    Si ya tenemos guardado datos_osm_estadios.csv, lo lee para no repetir llamadas.
    """
    if os.path.exists("datos_osm_estadios.csv"): # Para no repetir las llamadas si ya tenemos el csv
        return pd.read_csv("datos_osm_estadios.csv")

    estadios = pd.read_excel(excel)
    if "nombre_real" not in estadios.columns:
        estadios["nombre_real"] = estadios["estadio"].apply(nombre_real)

    latitudes, longitudes, paises, busquedas = [], [], [], []
    for i in range(len(estadios)):
        estadio = estadios.loc[i, "estadio"]
        nombre = estadios.loc[i, "nombre_real"]
        ciudad = estadios.loc[i, "ciudad_partido"]
        pais = estadios.loc[i, "pais_partido"]

        # Vamos probando de la búsqueda más concreta a la más general
        textos = [f"{nombre}, {ciudad}", nombre, estadio]

        # Mientras no haya resultado y queden todavía textos por probar, continua
        resultado = None
        usado = None
        j = 0
        while resultado is None and j < len(textos):
            resultado = buscar_coordenadas(textos[j], pais)
            if resultado is not None:
                usado = textos[j]
            j = j + 1

        if resultado is None:
            latitudes.append(None)
            longitudes.append(None)
            paises.append(None)
        else:
            latitudes.append(float(resultado["lat"]))
            longitudes.append(float(resultado["lon"]))
            paises.append(resultado.get("address", {}).get("country_code", "").upper())
        busquedas.append(usado)
        print(f"{estadio:<50} -> {latitudes[-1]}, {longitudes[-1]}")

    estadios["latitud"] = latitudes
    estadios["longitud"] = longitudes
    estadios["pais_osm"] = paises   # País seguún OpenStreetMap (para revisarlo)
    estadios["busqueda"] = busquedas  # texto con el que se ha encontrado
    estadios.to_csv("datos_osm_estadios.csv", index=False)
    
    return estadios


def revisar_coordenadas(estadios):
    """
    Revisa los 16 estadios: que ninguno esté vacío y que todos caigan en
    Estados Unidos, México o Canadá. Devuelve una lista con los problemas.
    """
    problemas = []
    for i in range(len(estadios)):
        estadio = estadios.loc[i, "estadio"]
        pais = estadios.loc[i, "pais_osm"]
        if pd.isna(estadios.loc[i, "latitud"]):
            problemas.append(f"{estadio}: sin coordenadas")
        elif pais not in ["US", "MX", "CA"]:
            problemas.append(f"{estadio}: cae fuera de EE.UU., México o Canadá (en {pais})")
    return problemas


# ------------------------------------------
# 3. Partidos y goles por estadio
# ------------------------------------------

RONDAS = {"Group Stage": "Fase de Grupos", "Round of 32": "Dieciseisavos", "Round of 16": "Octavos",
          "Quarter-finals": "Cuartos", "Semi-finals": "Semifinales",
          "Third-place match": "Tercer puesto", "Final": "Final"}  # rondas en español y en el orden del torneo


def partidos_por_estadio(estadios, ronda="Todas"):
    """
    Cuenta los partidos jugados y suma los goles marcados (locales + visitantes), (sin
    contar las tandas de penaltis) en cada estadio. Lo une a las coordenadas.
    Se usa ronda para filtrar una ronda concreta.
    """
    partidos = pd.read_excel("partidosWC26.xlsx")
    partidos["ronda_es"] = partidos["ronda"].replace(RONDAS)
    if ronda != "Todas":
        partidos = partidos[partidos["ronda_es"] == ronda]

    partidos = partidos.assign(goles=partidos["marcador_local"] + partidos["marcador_visitante"])
    resumen = partidos.groupby("estadio").agg(partidos=("index_partido", "count"), goles=("goles", "sum")).reset_index()
    resumen["goles_por_partido"] = (resumen["goles"] / resumen["partidos"]).round(2)

    # Usamos inner porque si en una ronda no se jugó en un estadio, no queremos que ese estadio salga en el mapa
    datos = estadios.merge(resumen, on="estadio", how="inner")  
    return datos.dropna(subset=["latitud", "longitud"])     # quitamos los que no tengan coordenadas


# ------------------------------------------
# 4. Mapa con burbujas
# ------------------------------------------


def mapa_estadios(datos, titulo):
    """Mapa de Norteamérica con una burbuja por estadio"""

    # scatter_geo es como px.scatter, pero en vez de x e y recibe la latitud y la longitud
    fig = px.scatter_geo(
        datos,
        lat="latitud",
        lon="longitud",
        size="partidos", # tamaño de la burbuja = partidos jugados
        color="goles", # color de la burbuja = goles marcados
        hover_name="estadio",
        hover_data={"ciudad_partido": True, "goles_por_partido": ":.2f"},
        labels={"partidos": "Partidos", "goles": "Goles", "ciudad_partido": "Ciudad",
                "goles_por_partido": "Goles por partido"},
        scope="north america", # para que solo se vea Norteamérica
        fitbounds="locations", # acerca el mapa a la zona de los estadios
        color_continuous_scale="Reds", # cuanto más oscuro = más goles
        size_max=20 # limita el tamaño de las burbujas (para que no salgan muy grandes)
    )
    # Algunos ajustes de presentación
    fig.update_layout(template="plotly_white", title=titulo)
    fig.update_traces(marker_line_width=1, marker_line_color="#424242") # borde gris oscuro para que se vean también las burbujas más claritas
    fig.update_geos(showcountries=True, countrycolor="#9E9E9E", showland=True, landcolor="#F5F5F5", showocean=True, oceancolor="#E3F2FD") # diferencia en el mapa el mar / tierra etc
    return fig


# ------------------------------------------
# 5. Selector de ronda y función parte2()
# ------------------------------------------


def parte2():
    st.header("Estadios del Mundial 2026")

    leer_estadios()
    estadios = coordenadas_estadios("estadiosWC26.xlsx")
    problemas = revisar_coordenadas(estadios)
    if len(problemas) > 0:
        st.info("Revisar: " + "; ".join(problemas))
    else:
        st.write(f"Todos los {len(estadios)} estadios localizados en EE.UU, México o Canadá.")

    columna, _ = st.columns([1, 3])
    ronda = columna.selectbox("Ronda", ["Todas"] + list(RONDAS.values()))
    datos = partidos_por_estadio(estadios, ronda)
    if datos.empty: # por si en una ronda no hay partidos
        st.info("No hay partidos en esta ronda.")
        return

    titulo = "Estadios del Mundial 2026 - " + ("todas las rondas" if ronda == "Todas" else ronda)
    st.plotly_chart(mapa_estadios(datos, titulo))

    # Tabla con los datos del mapa, de más a menos partidos
    st.dataframe(datos[["estadio", "ciudad_partido", "pais_partido", "partidos", "goles", "goles_por_partido", "latitud", "longitud"]].sort_values("partidos", ascending=False), hide_index=True)

parte2()
