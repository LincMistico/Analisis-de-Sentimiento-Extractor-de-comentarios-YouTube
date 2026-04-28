import pandas as pd
import language_tool_python
import os
from tkinter import Tk, filedialog
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import threading

# Configuración de depuración
DEBUG = True

def log_debug(message):
    if DEBUG:
        print(f"[DEBUG] {time.strftime('%H:%M:%S')} - {message}")

# Oculta la ventana principal de Tkinter
log_debug("Inicializando interfaz para selección de archivo")
Tk().withdraw()

# Seleccionar archivo CSV
log_debug("Solicitando al usuario que seleccione un archivo CSV")
archivo_csv = filedialog.askopenfilename(
    title="Selecciona el archivo CSV con comentarios",
    filetypes=[("Archivos CSV", "*.csv")]
)

# Verificar que se haya seleccionado un archivo
if not archivo_csv:
    print("No se seleccionó ningún archivo.")
    exit()

# Cargar el archivo CSV
log_debug(f"Cargando archivo: {archivo_csv}")
try:
    df = pd.read_csv(archivo_csv)
    log_debug(f"Archivo cargado correctamente. Filas: {len(df)}")
except Exception as e:
    print(f"Error al leer el archivo: {e}")
    exit()

# Verificar que exista la columna 'Comentario'
if 'Comentario' not in df.columns:
    print("No se encontró la columna 'Comentario'.")
    exit()

# Inicializar el corrector ortográfico en español con manejo de errores mejorado
log_debug("Inicializando corrector ortográfico")
tool = None
try:
    tool = language_tool_python.LanguageTool('es')
except Exception as e:
    print(f"Error al inicializar el corrector ortográfico: {e}")
    exit()

# Función para corregir un comentario con mejor manejo de errores
def corregir(texto, idx):
    if pd.isnull(texto) or str(texto).strip() == "":
        log_debug(f"Comentario {idx} vacío - omitiendo")
        return texto, idx
    
    log_debug(f"Procesando comentario {idx}")
    try:
        if tool is None:
            log_debug(f"Herramienta de corrección no disponible para comentario {idx}")
            return texto, idx
        
        texto_str = str(texto)
        if not texto_str.strip():
            return texto, idx
            
        # Añadir timeout para evitar bloqueos
        resultado = None
        try:
            resultado = tool.correct(texto_str)
        except Exception as e:
            log_debug(f"Error en corrección para comentario {idx}: {str(e)}")
            resultado = texto_str
            
        return resultado, idx
        
    except Exception as e:
        log_debug(f"Error general corrigiendo comentario {idx}: {str(e)}")
        return texto, idx

# Configuración de multiprocesamiento
BATCH_SIZE = 5000
num_workers = 2  # Limitar a 8 hilos máximo para evitar sobrecarga
log_debug(f"Configurando multiprocesamiento con {num_workers} hilos")

# Crear nombre del archivo de salida
base, ext = os.path.splitext(archivo_csv)
archivo_salida = f"{base}_Ortografiado{ext}"
log_debug(f"Archivo de salida: {archivo_salida}")

# Procesamiento por lotes con mejor manejo de errores
total_comentarios = len(df)
procesados = 0
start_time = time.time()

try:
    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        futures = []
        resultados = {}
        
        # Enviar todas las tareas al executor con manejo de excepciones
        for idx, row in df.iterrows():
            try:
                futures.append(executor.submit(corregir, row['Comentario'], idx))
            except Exception as e:
                log_debug(f"Error al enviar tarea para comentario {idx}: {str(e)}")
                df.at[idx, 'Comentario'] = row['Comentario']  # Mantener el original
        
        # Procesar resultados conforme van llegando
        for future in as_completed(futures):
            try:
                texto_corregido, idx = future.result()
                df.at[idx, 'Comentario'] = texto_corregido
                procesados += 1
                
                # Guardar progreso cada BATCH_SIZE comentarios
                if procesados % BATCH_SIZE == 0:
                    log_debug(f"Procesados {procesados}/{total_comentarios} comentarios - Guardando archivo temporal")
                    try:
                        df.to_csv(archivo_salida, index=False)
                    except Exception as e:
                        log_debug(f"Error guardando archivo temporal: {str(e)}")
                
                # Mostrar progreso
                if procesados % 100 == 0:
                    elapsed = time.time() - start_time
                    speed = procesados / elapsed if elapsed > 0 else 0
                    print(f"\rProgreso: {procesados}/{total_comentarios} ({procesados/total_comentarios:.1%}) | Velocidad: {speed:.1f} coments/s", end="")
                    
            except Exception as e:
                log_debug(f"Error procesando resultado futuro: {str(e)}")
                continue

except Exception as e:
    log_debug(f"Error en el procesamiento principal: {str(e)}")

# Guardar el archivo final con manejo de errores
log_debug("Procesamiento completado - Guardando archivo final")
try:
    df.to_csv(archivo_salida, index=False)
except Exception as e:
    print(f"\nError al guardar el archivo final: {e}")
    # Intentar guardar con otro nombre si falla
    try:
        backup_name = f"{base}_Ortografiado_backup{ext}"
        df.to_csv(backup_name, index=False)
        print(f"Archivo guardado como backup: {backup_name}")
    except Exception as e2:
        print(f"Error crítico al guardar backup: {e2}")

elapsed_total = time.time() - start_time
print(f"\nProceso completado en {elapsed_total:.2f} segundos")
print(f"Archivo corregido guardado como: {archivo_salida}")