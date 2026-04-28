# Configuración global de la aplicación
API_KEY = "AIzaSyAxQGBGU0ZtcwYASevChgwtnLuqPPkxVcM"
QUOTA_LIMIT = 10000  # Límite de cuota estándar de la API

# Columnas para los DataFrames y CSVs
COLUMNAS_DESEADAS = [
    "Comentario", "Autor", "Likes_Comentario", "Fecha_Publicacion_Comentario",
    "URL_Video", "Titulo_Video", "Descripcion_Video", "Tags", "Fecha_Publicacion_Video",
    "Categoria_ID", "Idioma", "Duracion", "Numero_Views", "Numero_Likes", 
    "Numero_Comentarios", "Pais_Canal", "Subscriptores_Canal", "Canal_Titulo"
]

# Configuración de NLTK
NLTK_CONFIG = {
    'stopwords': 'spanish',
    'lemmatizer': 'wordnet',
    'tokenizer_pattern': r'\w+|[\U0001F600-\U0001F64F]'
}

# Configuración de gráficos
GRAPH_STYLE = 'ggplot'
GRAPH_SIZE = (12, 6)
COLORS = {
    'primary': 'skyblue',
    'secondary': 'lightgreen',
    'tertiary': 'lightcoral'
}