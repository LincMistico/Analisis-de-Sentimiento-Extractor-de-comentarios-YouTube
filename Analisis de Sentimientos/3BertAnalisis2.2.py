import pandas as pd
from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline
from tkinter import Tk, filedialog
import os
from tqdm import tqdm

# ===========================
# Configuración del modelo BETO
# ===========================
modelo = "finiteautomata/beto-sentiment-analysis"
tokenizer = AutoTokenizer.from_pretrained(modelo)
model = AutoModelForSequenceClassification.from_pretrained(modelo)

sentiment_analyzer = pipeline(
    "sentiment-analysis",
    model=model,
    tokenizer=tokenizer,
    top_k=None,      # devuelve todas las probabilidades
    truncation=True  # trunca secuencias > 512 tokens
)

# ===========================
# Selección del CSV de entrada
# ===========================
Tk().withdraw()
ruta_csv = filedialog.askopenfilename(
    title="Selecciona tu archivo CSV",
    filetypes=[("CSV files", "*.csv")]
)

if not ruta_csv:
    print("No se seleccionó ningún archivo. Saliendo...")
    exit()

# ===========================
# Leer CSV
# ===========================
df = pd.read_csv(ruta_csv)

if "Comentario" not in df.columns:
    print("❌ El archivo no contiene la columna 'Comentario'")
    exit()

# ===========================
# Procesamiento en lotes
# ===========================
batch_size = 500
comentarios = df["Comentario"].astype(str).tolist()
resultados = []

for i in tqdm(range(0, len(comentarios), batch_size), desc="Procesando"):
    batch = comentarios[i:i+batch_size]
    salidas = sentiment_analyzer(batch)
    for salida in salidas:
        scores = {r["label"]: r["score"] for r in salida}
        resultados.append([
            scores.get("POS", 0),
            scores.get("NEG", 0),
            scores.get("NEU", 0)
        ])

# ===========================
# Agregar resultados al DataFrame original
# ===========================
df["Prob_POS"] = [r[0] for r in resultados]
df["Prob_NEG"] = [r[1] for r in resultados]
df["Prob_NEU"] = [r[2] for r in resultados]

# ===========================
# Crear nombre del archivo de salida
# ===========================
nombre_base, extension = os.path.splitext(ruta_csv)
ruta_salida = f"{nombre_base}_bertanalisis{extension}"

# ===========================
# Guardar CSV
# ===========================
df.to_csv(ruta_salida, index=False, encoding="utf-8-sig")

print(f"✅ Análisis completado. Resultados guardados en '{ruta_salida}'\n")

# ===========================
# Resumen final
# ===========================
print("📊 Resumen del CSV final:")
print(f"- Número total de filas: {len(df)}")
print(f"- Valores nulos por columna:\n{df[['Prob_POS', 'Prob_NEG', 'Prob_NEU']].isnull().sum()}\n")
print("Estadísticas básicas de las columnas de probabilidad:")
print(df[['Prob_POS', 'Prob_NEG', 'Prob_NEU']].describe())