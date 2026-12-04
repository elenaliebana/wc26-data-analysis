"""Bloque 4 - Mundial 2026"""


# =====================================================================
# PARTE 1 (ELENA)
# =====================================================================




# ----- FIN PARTE 1 -----






# =====================================================================
# PARTE 2 (MARIA)
# =====================================================================

import os
import re
import time

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

# ------------------------------------------
# 1. Leer los estadios
# ------------------------------------------


def nombre_real(estadio):
    """Saca el nombre real del estadio, que va entre paréntesis (es el que usa OpenStreetMap)"""

    # Hay que sacar lo que está entre paréntesis con regex
    encontrado = re.search(r"\(([^)]+)\)", estadio)
    if encontrado:
        return encontrado.group(1)
    return estadio     # si no hay paréntesis lo dejamos igual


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
    estadios.to_excel("estadiosWC26.xlsx", index=False)        # Excel con los nombres de los estadios
    return estadios 



# ------------------------------------------
# 2. Consultar las coordenadas
# ------------------------------------------


# Para pasar de un nombre a coordenadas con Nominatim (buscador oficial de OSM)
URL_NOMINATIM = "https://nominatim.openstreetmap.org/search?q=<texto>&format=jsonv2"
HEADERS_OSM = {"User-Agent": "wc26-data-analysis/1.0 (proyecto universitario ICAI)"}    # identificarse
PAISES_OSM = {"USA": "us", "MEX": "mx", "CAN": "ca"}  # código del excel -> código de Nominatim

def buscar_coordenadas(texto, pais=None):
    """Consulta a Nominatim y devuelve el mejor resultado (None si no hay)"""
    
    params = {"q": texto, "format": "jsonv2", "limit": 5, "addressdetails": 1}
    if pais:
        params["codigos_pais"] = PAISES_OSM.get(str(pais).upper())      # solo busca en se país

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
    if os.path.exists("datos_osm_estadios.csv"):        # Para no repetir las llamadas si ya tenemos el csv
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
    estadios["busqueda"] = busquedas    # texto con el que se ha encontrado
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

    ronda = st.sidebar.selectbox("Ronda", ["Todas"] + list(RONDAS.values()))
    datos = partidos_por_estadio(estadios, ronda)
    if datos.empty: # por si en una ronda no hay partidos
        st.info("No hay partidos en esta ronda.")
        return

    titulo = "Estadios del Mundial 2026 - " + ("todas las rondas" if ronda == "Todas" else ronda)
    st.plotly_chart(mapa_estadios(datos, titulo))

    # Tabla con los datos del mapa, de más a menos partidos
    st.dataframe(datos[["estadio", "ciudad_partido", "pais_partido", "partidos", "goles",
                        "goles_por_partido", "latitud", "longitud"]].sort_values("partidos", ascending=False))


parte2()
# ----- FIN PARTE 2 -----