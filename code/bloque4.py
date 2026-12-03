"""Bloque 4 - Mundial 2026"""

import os
import pandas as pd
import requests
import plotly.express as px
import streamlit as st
import re

st.set_page_config(page_title="Mundial 2026", layout="wide")
st.title("Mundial 2026: Bloque 4")

# =====================================================================
# PARTE 1 (ELENA)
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

    st.header("Parte 1: jugadores y ligas")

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
    st.write(f"Nacidos entre enero y junio: {primer_semestre:.1f}%")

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
    st.write(f"Jugadores en las 5 Grandes Ligas: {en_grandes} de {total} ({en_grandes / total * 100:.1f}%)")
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

parte1()

# ----- FIN PARTE 1 -----






# =====================================================================
# PARTE 2 (MARIA)
# =====================================================================




# ----- FIN PARTE 2 -----