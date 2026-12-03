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


# 1. Leer los estadios


def nombre_real(estadio):
    """
    Los estadios vienen como "Atlanta Stadium (Mercedes-Benz Stadium)":
    el nombre que usa la FIFA y entre paréntesis el nombre real, este es el 
    que aparece en OpenStreetMap.
    """
    # Hay que sacar lo que está entre paréntesis con regex
    encontrado = re.search(r"\(([^)]+)\)", estadio)
    if encontrado:
        return encontrado.group(1)
    return estadio     # si no hay paréntesis ponemos el nombre tal cual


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
    estadios.to_excel("estadiosWC26.xlsx", index=False)
    return estadios 




# 2. Consultar las coordenadas



# Para pasar de un nombre a coordenadas con Nominatim (buscador oficial de OSM)
URL_NOMINATIM = "https://nominatim.openstreetmap.org/search?q=<texto>&format=jsonv2"
HEADERS_OSM = {"User-Agent": "wc26-data-analysis/1.0 (proyecto universitario ICAI)"}    # identificarse
PAISES_OSM = {"USA": "us", "MEX": "mx", "CAN": "ca"}  # código del excel -> código de Nominatim

def buscar_coordenadas(texto, pais=None):
    """Consulta a Nominatim y devuelve el mejor resultado (None si no hay)"""
    
    params = {"q": texto, "format": "jsonv2", "limit": 5, "addressdetails": 1}
    if pais:
        params["countrycodes"] = PAISES_OSM.get(str(pais).upper())

    r = requests.get(URL_NOMINATIM, params=params, headers=HEADERS_OSM, timeout=10)
    r.raise_for_status()
    time.sleep(1)  # Nominatim solo permite una consulta por segundo como máximo 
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
    if os.path.exists("datos_osm_estadios.csv"):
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
    estadios["pais_osm"] = paises
    estadios["busqueda"] = busquedas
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


# ----- FIN PARTE 2 -----