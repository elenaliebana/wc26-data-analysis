# wc26-data-analysis

Análisis y visualización de datos del Mundial de Fútbol 2026 (partidos, jugadores y eventos)

## Contenido del repositorio

| Carpeta o archivo | Qué contiene |
|---|---|
| `code/bloque1.py`, `code/bloque2.py` | Scripts de los bloques 1 y 2 |
| `Dashboards/` | Dashboard de Power BI (bloque 3) |
| `code/bloque4.py` | **Bloque 4**: aplicación de Streamlit con las dos partes del trabajo |
| `datasetsWC26/` | Datos originales y exploración inicial |
| `partidosWC26.xlsx`, `jugadoresWC26.xlsx`, `eventosWC26.xlsx` | Datos del Mundial 2026 (partidos, jugadores y eventos) |
| `datos_api_mundial.csv`, `datos_api_ligas.csv` | Datos descargados de football-data.org (copia local para no repetir llamadas) |
| `estadiosWC26.xlsx`, `datos_osm_estadios.csv` | Estadios y sus coordenadas obtenidas de OpenStreetMap |
| `docs/` | Documentación |

### Bloque 1: limpieza de datos. 
Se parte de tres archivos del Mundial 2026 (partidos, jugadores y eventos) con datos erróneos o inconsistentes. Con pandas se revisan y se corrigen (por ejemplo, los penaltis, las notas de los jugadores, las posiciones y las rondas) y se obtienen versiones limpias de los tres Excel, que son las que usan los bloques siguientes.

### Bloque 2: análisis y visualización con Python. 
Con los datos ya limpios se analizan los partidos, los jugadores y los eventos con pandas y se representan con gráficos, entre ellos mapas de calor.

### Bloque 3: cuadro de mando en Power BI. 
Se construye un modelo de datos con relaciones entre partidos, jugadores y eventos, y un panel por selección con: un selector de las 48 selecciones, la plantilla con las estadísticas de cada jugador, un resumen estadístico (victorias, empates y derrotas, goles marcados y encajados y calificación media), la actuación por fases del torneo y un elemento adicional. El archivo .pbix está en Dashboards/.

### Bloque 4: APIs, OpenStreetMap y Streamlit. 
Se obtienen datos nuevos desde una API de fútbol y desde OpenStreetMap y se presentan en una aplicación de Streamlit. Todo el código está en un único archivo, code/bloque4.py, dividido en dos partes, una por integrante:

#### Parte 1: jugadores y ligas, con datos de la API de football-data.org.
 football-data.org incluye el Mundial y las 5 grandes ligas, y devuelve la plantilla de cada selección con nombre, posición, fecha de nacimiento y nacionalidad. Con esos datos se hace un gráfico del número de jugadores por mes de nacimiento (con el porcentaje de nacidos entre enero y junio) y un análisis de las 5 Grandes Ligas: se asigna a cada jugador la liga de su club (Premier League, La Liga, Bundesliga, Serie A, Ligue 1 u "Otra") y se muestran los jugadores por liga, la distribución de cada selección entre las ligas y la comparación del porcentaje en las 5 Grandes Ligas con los Mundiales de Rusia 2018 y Qatar 2022.

#### Parte 2: estadios y mapa, con datos de OpenStreetMap (buscador Nominatim). 
Se obtienen los 16 estadios del torneo a partir de partidosWC26.xlsx y sus coordenadas, y se comprueba que todos caen en Estados Unidos, México o Canadá. Después se dibuja un mapa de Norteamérica con una burbuja por estadio (el tamaño indica los partidos jugados y el color los goles marcados), con un selector lateral para filtrar por ronda y una tabla con los datos.