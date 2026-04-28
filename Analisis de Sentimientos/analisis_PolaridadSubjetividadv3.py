import pandas as pd
from textblob import TextBlob
from googletrans import Translator
from tkinter import Tk, filedialog, simpledialog
import os
import time
from datetime import datetime

# Inicializa el traductor
translator = Translator()

def traducir_y_analizar(texto, contador_total):
    try:
        traduccion = translator.translate(texto, src='es', dest='en').text
        blob = TextBlob(traduccion)
        
        # Mostrar progreso cada 100 comentarios
        if contador_total % 100 == 0:
            print(f"📊 Procesados: {contador_total} | Texto: {texto[:50]}...")
            
        return blob.sentiment.polarity, blob.sentiment.subjectivity
    except Exception as e:
        print(f"❌ Error al analizar texto ({contador_total}): {e}")
        return None, None

def analizar_columna(df, columna, ruta_original, archivo_salida, fila_inicio):
    polaridades = []
    subjetividades = []
    contador_total = 0
    inicio_tiempo = time.time()
    
    for idx, texto in enumerate(df[columna]):
        # Saltar filas hasta llegar a la fila de inicio
        if idx < fila_inicio:
            polaridades.append(None)
            subjetividades.append(None)
            continue
            
        contador_total += 1
        
        if pd.isna(texto):
            polaridades.append(None)
            subjetividades.append(None)
        else:
            pol, sub = traducir_y_analizar(str(texto), contador_total + fila_inicio)
            polaridades.append(pol)
            subjetividades.append(sub)
        
        # Actualizar el DataFrame con el progreso
        df.loc[idx, f'{columna}_Polaridad'] = pol
        df.loc[idx, f'{columna}_Subjetividad'] = sub
        
        # Guardar progreso cada 5000 comentarios (sobreescribiendo el mismo archivo)
        if contador_total % 5000 == 0:
            tiempo_transcurrido = time.time() - inicio_tiempo
            tiempo_promedio = tiempo_transcurrido / contador_total
            tiempo_restante = tiempo_promedio * (len(df) - fila_inicio - contador_total)
            
            print(f"\n💾 Guardando progreso en {contador_total + fila_inicio} comentarios...")
            print(f"⏱️  Tiempo transcurrido: {tiempo_transcurrido/60:.2f} minutos")
            print(f"📈 Tiempo estimado restante: {tiempo_restante/60:.2f} minutos")
            print(f"📁 Guardando en: {archivo_salida}")
            
            # Guardar sobreescribiendo el mismo archivo
            guardar_csv(df, archivo_salida)
            
            # Pequeña pausa para evitar sobrecarga
            time.sleep(1)
    
    return contador_total

def guardar_csv(df, ruta_salida):
    try:
        df.to_csv(ruta_salida, index=False)
        print(f"✅ Progreso guardado exitosamente")
        return True
    except Exception as e:
        print(f"❌ Error al guardar archivo: {e}")
        return False

def obtener_nombre_archivo_salida(ruta_original):
    nombre, ext = os.path.splitext(ruta_original)
    return f"{nombre}_polarizado.csv"

def seleccionar_archivo_csv():
    root = Tk()
    root.withdraw()
    archivo = filedialog.askopenfilename(
        title="Selecciona el archivo CSV con comentarios",
        filetypes=[("CSV files", "*.csv"), ("Todos los archivos", "*.*")]
    )
    return archivo

def obtener_fila_inicio(total_filas):
    root = Tk()
    root.withdraw()
    fila_inicio = simpledialog.askinteger(
        "Fila de inicio",
        f"Ingresa el número de fila desde donde deseas comenzar el análisis (0-{total_filas-1}):",
        minvalue=0,
        maxvalue=total_filas-1,
        initialvalue=0
    )
    root.destroy()
    return fila_inicio if fila_inicio is not None else 0

def mostrar_estadisticas(df, columnas_analizadas):
    print("\n" + "="*60)
    print("📊 ESTADÍSTICAS DEL ANÁLISIS")
    print("="*60)
    
    for col in columnas_analizadas:
        pol_col = f'{col}_Polaridad'
        sub_col = f'{col}_Subjetividad'
        
        if pol_col in df.columns:
            polaridad_no_nula = df[pol_col].notna().sum()
            polaridad_promedio = df[pol_col].mean()
            
            print(f"\n📈 {col}:")
            print(f"   Comentarios analizados: {polaridad_no_nula}/{len(df)}")
            print(f"   Polaridad promedio: {polaridad_promedio:.3f}")
            
            if sub_col in df.columns:
                subjetividad_promedio = df[sub_col].mean()
                print(f"   Subjetividad promedio: {subjetividad_promedio:.3f}")

def main():
    print("🚀 INICIANDO ANÁLISIS DE SENTIMIENTOS")
    print("="*50)
    
    ruta_csv = seleccionar_archivo_csv()
    if not ruta_csv:
        print("❌ No se seleccionó ningún archivo.")
        return
    
    print(f"📁 Archivo seleccionado: {ruta_csv}")
    
    try:
        df = pd.read_csv(ruta_csv)
        print(f"📊 Filas cargadas: {len(df)}")
    except Exception as e:
        print(f"❌ Error al leer el archivo CSV: {e}")
        return

    # Preguntar desde qué fila comenzar
    fila_inicio = obtener_fila_inicio(len(df))
    print(f"🔢 Comenzando análisis desde la fila: {fila_inicio}")

    # Obtener nombre del archivo de salida (siempre el mismo)
    archivo_salida = obtener_nombre_archivo_salida(ruta_csv)
    print(f"📂 Archivo de salida: {archivo_salida}")

    columnas_a_analizar = []
    for col in ['Comentario', 'Titulo_Video', 'Descripcion_Video']:
        if col in df.columns:
            columnas_a_analizar.append(col)
            print(f"✅ Columna encontrada: {col}")
        else:
            print(f"⚠️  Columna no encontrada: {col}")

    if not columnas_a_analizar:
        print("❌ No hay columnas válidas para analizar.")
        return

    # Crear columnas vacías para los resultados (si no existen)
    for col in columnas_a_analizar:
        if f'{col}_Polaridad' not in df.columns:
            df[f'{col}_Polaridad'] = None
        if f'{col}_Subjetividad' not in df.columns:
            df[f'{col}_Subjetividad'] = None

    print(f"\n🔍 Iniciando análisis desde la fila {fila_inicio} de {len(df)} comentarios...")
    print("💾 Se guardará el progreso cada 5000 comentarios (sobreescribiendo el mismo archivo)")
    print("⏰ Este proceso puede tomar varias horas/días...")
    print("="*50)

    inicio_total = time.time()
    
    for col in columnas_a_analizar:
        print(f"\n🎯 Analizando columna: {col}")
        col_inicio = time.time()
        
        total_analizados = analizar_columna(df, col, ruta_csv, archivo_salida, fila_inicio)
        
        col_tiempo = time.time() - col_inicio
        print(f"✅ Columna '{col}' completada en {col_tiempo/60:.2f} minutos")

    # Guardar resultado final
    print(f"\n💾 Guardando resultado final...")
    guardar_csv(df, archivo_salida)

    tiempo_total = time.time() - inicio_total
    print(f"\n🎉 ANÁLISIS COMPLETADO EN {tiempo_total/60:.2f} MINUTOS")
    
    # Mostrar estadísticas
    mostrar_estadisticas(df, columnas_a_analizar)
    
    print(f"\n📋 Resumen final:")
    print(f"   Archivo original: {ruta_csv}")
    print(f"   Archivo de salida: {archivo_salida}")
    print(f"   Fila de inicio: {fila_inicio}")
    print(f"   Tiempo total: {tiempo_total/3600:.2f} horas")
    print("="*50)

if __name__ == "__main__":
    main()