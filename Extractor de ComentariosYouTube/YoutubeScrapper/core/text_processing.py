import re
import pandas as pd
import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import RegexpTokenizer
from config import NLTK_CONFIG

# Descargar recursos de NLTK si no están disponibles
try:
    nltk.data.find(f'corpora/{NLTK_CONFIG["stopwords"]}')
    nltk.data.find(f'corpora/{NLTK_CONFIG["lemmatizer"]}')
except LookupError:
    nltk.download(NLTK_CONFIG["stopwords"])
    nltk.download(NLTK_CONFIG["lemmatizer"])

# Configurar herramientas de NLP
stop_words = set(stopwords.words(NLTK_CONFIG['stopwords']))
lemmatizer = WordNetLemmatizer()
regex_tokenizer = RegexpTokenizer(NLTK_CONFIG['tokenizer_pattern'])

def limpiar_texto(texto):
    """Limpia el texto eliminando URLs, menciones, hashtags, etc."""
    if pd.isna(texto):
        return ""
    
    texto = str(texto).lower()
    texto = re.sub(r'http\S+', '', texto)  # Eliminar URLs
    texto = re.sub(r'@\w+', '', texto)     # Eliminar menciones
    texto = re.sub(r'#\w+', '', texto)     # Eliminar hashtags
    texto = re.sub(r'\d+', '', texto)      # Eliminar números
    texto = re.sub(r'[^\w\s\U0001F600-\U0001F64F]', '', texto)  # Mantener emojis
    return texto.strip()

def procesar_texto(texto):
    """Tokeniza, limpia y lematiza el texto"""
    try:
        palabras = regex_tokenizer.tokenize(texto)
        palabras_filtradas = [
            lemmatizer.lemmatize(palabra) 
            for palabra in palabras 
            if palabra not in stop_words and len(palabra) > 1
        ]
        return ' '.join(palabras_filtradas)
    except Exception as e:
        print(f"Error procesando texto: {e}")
        return ""

def procesar_dataframe(df, columnas_texto):
    """Aplica procesamiento de texto a un DataFrame completo"""
    if df.empty:
        return df.copy()
        
    print("\nIniciando procesamiento de texto...")
    
    try:
        for col in columnas_texto:
            if col in df.columns:
                print(f"Procesando columna: {col}")
                df[col] = df[col].fillna("").apply(
                    lambda x: procesar_texto(limpiar_texto(x)) if pd.notna(x) else ""
                )
        
        if 'Comentario' in df.columns:
            antes = len(df)
            df = df[df['Comentario'].astype(str).str.strip().astype(bool)].copy()
            df.drop_duplicates(subset=['Comentario'], keep='first', inplace=True)
            print(f"Comentarios vacíos/duplicados eliminados: {antes - len(df)}")
        
        return df
        
    except Exception as e:
        print(f"Error en procesamiento de dataframe: {e}")
        return df