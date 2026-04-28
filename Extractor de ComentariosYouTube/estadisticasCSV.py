import pandas as pd
from datetime import datetime
import re
import os

def parse_duration(duration_str):
    """
    Convierte una cadena de duración ISO 8601 (como PT5M30S) a minutos decimales
    """
    if not isinstance(duration_str, str) or pd.isna(duration_str):
        return 0.0
    
    # Extraer minutos
    minutes_match = re.search(r'(\d+)M', duration_str)
    minutes = float(minutes_match.group(1)) if minutes_match else 0.0
    
    # Extraer segundos
    seconds_match = re.search(r'(\d+)S', duration_str)
    seconds = float(seconds_match.group(1)) if seconds_match else 0.0
    
    return minutes + (seconds / 60)

def generar_informe(input_csv):
    try:
        # Obtener el nombre base del archivo sin extensión
        base_name = os.path.splitext(os.path.basename(input_csv))[0]
        output_txt = f"{base_name}_informe.txt"
        
        # Leer el archivo CSV
        df = pd.read_csv(input_csv)
        
        # Convertir fechas a formato datetime
        df['Fecha_Publicacion_Comentario'] = pd.to_datetime(df['Fecha_Publicacion_Comentario'])
        df['Fecha_Publicacion_Video'] = pd.to_datetime(df['Fecha_Publicacion_Video'])
        
        # Calcular estadísticas generales
        total_comentarios = len(df)
        total_videos = df['URL_Video'].nunique()
        autores_unicos = df['Autor'].nunique()
        
        # Calcular rangos de fechas
        fecha_min_video = df['Fecha_Publicacion_Video'].min().strftime('%Y-%m-%d')
        fecha_max_video = df['Fecha_Publicacion_Video'].max().strftime('%Y-%m-%d')
        fecha_min_comentario = df['Fecha_Publicacion_Comentario'].min().strftime('%Y-%m-%d')
        fecha_max_comentario = df['Fecha_Publicacion_Comentario'].max().strftime('%Y-%m-%d')
        
        # Distribución mensual de videos
        videos_por_mes = df.groupby(df['Fecha_Publicacion_Video'].dt.strftime('%Y-%m'))['URL_Video'].nunique()
        
        # Distribución mensual de comentarios
        comentarios_por_mes = df.groupby(df['Fecha_Publicacion_Comentario'].dt.strftime('%Y-%m'))['Comentario'].count()
        
        # Estadísticas de engagement
        avg_likes_comentario = df['Likes_Comentario'].mean().round(1)
        max_likes_comentario = df['Likes_Comentario'].max()
        min_likes_comentario = df['Likes_Comentario'].min()
        
        # Procesar duración correctamente
        df['Duracion_minutos'] = df['Duracion'].apply(parse_duration)
        avg_duracion = df['Duracion_minutos'].mean().round(1)
        max_duracion = df['Duracion_minutos'].max().round(1)
        min_duracion = df['Duracion_minutos'].min().round(1)
        
        avg_views = df.groupby('URL_Video')['Numero_Views'].first().mean().round()
        max_views = df.groupby('URL_Video')['Numero_Views'].first().max()
        avg_likes_video = df.groupby('URL_Video')['Numero_Likes'].first().mean().round()
        max_likes_video = df.groupby('URL_Video')['Numero_Likes'].first().max()
        
        # Distribución por país
        comentarios_por_pais = df['Pais_Canal'].value_counts().head(5)
        
        # Generar el informe con título personalizado
        with open(output_txt, 'w', encoding='utf-8') as f:
            f.write(f"📊 INFORME ESTADÍSTICO: {base_name.replace('_', ' ').title()}\n")
            f.write("="*60 + "\n\n")
            
            f.write("📈 RESUMEN GENERAL\n")
            f.write("="*60 + "\n")
            f.write(f"🔢 Comentarios recopilados: {total_comentarios:,}\n")
            f.write(f"🎥 Videos analizados: {total_videos}\n")
            f.write(f"👤 Autores únicos: {autores_unicos:,}\n\n")
            
            f.write("="*60 + "\n")
            f.write("📅 DISTRIBUCIÓN TEMPORAL\n")
            f.write("="*60 + "\n")
            f.write(f"📹 Videos publicados entre: {fecha_min_video} y {fecha_max_video}\n")
            f.write(f"💬 Comentarios publicados entre: {fecha_min_comentario} y {fecha_max_comentario}\n\n")
            
            f.write("📅 Distribución mensual de videos (únicos):\n")
            for mes, cantidad in videos_por_mes.items():
                f.write(f"   - {mes}: {cantidad} videos\n")
            
            f.write("\n📅 Distribución mensual de comentarios:\n")
            for mes, cantidad in comentarios_por_mes.items():
                f.write(f"   - {mes}: {cantidad} comentarios\n")
            
            f.write("\n" + "="*60 + "\n")
            f.write("📊 ESTADÍSTICAS DE ENGAGEMENT\n")
            f.write("="*60 + "\n")
            f.write(f"👍 Likes promedio por comentario: {avg_likes_comentario}\n")
            f.write(f"👑 Máximo likes en un comentario: {max_likes_comentario:,}\n")
            f.write(f"📉 Mínimo likes en un comentario: {min_likes_comentario}\n\n")
            
            f.write(f"🎬 Duración promedio de videos: {avg_duracion} minutos\n")
            f.write(f"⏳ Duración máxima: {max_duracion} minutos\n")
            f.write(f"⏱️ Duración mínima: {min_duracion} minutos\n\n")
            
            f.write(f"👀 Views promedio por video: {avg_views:,}\n")
            f.write(f"👀 Views máximo: {max_views:,}\n")
            f.write(f"❤️ Likes promedio por video: {avg_likes_video:,}\n")
            f.write(f"❤️ Likes máximo: {max_likes_video:,}\n\n")
            
            f.write("="*60 + "\n")
            f.write("🌎 DISTRIBUCIÓN POR PAÍS\n")
            f.write("="*60 + "\n")
            for pais, cantidad in comentarios_por_pais.items():
                f.write(f"   - {pais}: {cantidad:,} comentarios\n")
            
            f.write("\n" + "="*60 + "\n")
            f.write(f"📄 Informe generado el: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        
        print(f"Informe generado exitosamente como: {output_txt}")
        return output_txt
    
    except Exception as e:
        print(f"Error al procesar el archivo: {str(e)}")
        return None

# Uso del script con interfaz para seleccionar archivo
if __name__ == "__main__":
    import tkinter as tk
    from tkinter import filedialog, messagebox
    
    def seleccionar_archivo():
        root = tk.Tk()
        root.withdraw()
        archivo_csv = filedialog.askopenfilename(
            title="Seleccione el archivo CSV a analizar",
            filetypes=[("Archivos CSV", "*.csv"), ("Todos los archivos", "*.*")]
        )
        return archivo_csv
    
    archivo_csv = seleccionar_archivo()
    if archivo_csv:
        informe_generado = generar_informe(archivo_csv)
        if informe_generado:
            respuesta = messagebox.askyesno("Informe generado", 
                                          f"¿Desea abrir el informe generado?\n{informe_generado}")
            if respuesta:
                import os
                os.startfile(informe_generado)
    else:
        messagebox.showwarning("Operación cancelada", "No se seleccionó ningún archivo CSV.")