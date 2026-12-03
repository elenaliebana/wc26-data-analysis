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

# Leer los estadios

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


# ----- FIN PARTE 2 -----