import os
import json
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from config import GRAPH_STYLE, GRAPH_SIZE, COLORS

def convertir_duracion(duracion_iso):
    """Convierte una duración en formato ISO 8601 a segundos"""
    try:
        return pd.Timedelta(duracion_iso).total_seconds()
    except:
        return 0

def generar_estadisticas(df, palabra_clave):
    """Genera estadísticas descriptivas del DataFrame"""
    if df.empty:
        return {'palabra_clave': palabra_clave, 'error': 'DataFrame vacío'}
        
    stats = {'palabra_clave': palabra_clave}
    
    try:
        # Convertir fechas
        df['Fecha_Publicacion_Video'] = pd.to_datetime(df['Fecha_Publicacion_Video'], errors='coerce')
        df['Fecha_Publicacion_Comentario'] = pd.to_datetime(df['Fecha_Publicacion_Comentario'], errors='coerce')

        # Estadísticas básicas
        stats['comentarios_totales'] = int(len(df))
        stats['videos_unicos'] = int(df['URL_Video'].nunique())
        stats['autores_unicos'] = int(df['Autor'].nunique())

        # Análisis temporal
        if not df['Fecha_Publicacion_Video'].isnull().all():
            stats['rango_fechas_videos'] = {
                'inicio': df['Fecha_Publicacion_Video'].min().strftime('%Y-%m-%d'),
                'fin': df['Fecha_Publicacion_Video'].max().strftime('%Y-%m-%d')
            }
            stats['distribucion_meses_videos'] = df.drop_duplicates(subset=['URL_Video']).groupby(
                df['Fecha_Publicacion_Video'].dt.strftime('%Y-%m')).size().to_dict()

        if not df['Fecha_Publicacion_Comentario'].isnull().all():
            stats['rango_fechas_comentarios'] = {
                'inicio': df['Fecha_Publicacion_Comentario'].min().strftime('%Y-%m-%d'),
                'fin': df['Fecha_Publicacion_Comentario'].max().strftime('%Y-%m-%d')
            }
            stats['distribucion_meses_comentarios'] = df.groupby(
                df['Fecha_Publicacion_Comentario'].dt.strftime('%Y-%m')).size().to_dict()

        # Estadísticas de engagement
        df['Likes_Comentario'] = pd.to_numeric(df['Likes_Comentario'], errors='coerce')
        stats['likes_comentarios'] = {
            'promedio': float(df['Likes_Comentario'].mean(skipna=True)),
            'maximo': float(df['Likes_Comentario'].max(skipna=True)),
            'minimo': float(df['Likes_Comentario'].min(skipna=True)),
            'mediana': float(df['Likes_Comentario'].median(skipna=True))
        }

        # Duración de videos
        df['duracion_segundos'] = df['Duracion'].apply(convertir_duracion)
        stats['duracion_videos'] = {
            'promedio_segundos': float(df['duracion_segundos'].mean()),
            'promedio_minutos': float(df['duracion_segundos'].mean() / 60),
            'maximo_minutos': float(df['duracion_segundos'].max() / 60),
            'minimo_minutos': float(df['duracion_segundos'].min() / 60)
        }

        # Popularidad de videos
        df['Numero_Views'] = pd.to_numeric(df['Numero_Views'], errors='coerce').fillna(0)
        df['Numero_Likes'] = pd.to_numeric(df['Numero_Likes'], errors='coerce').fillna(0)
        stats['videos_populares'] = {
            'max_views': int(df['Numero_Views'].max()),
            'avg_views': float(df['Numero_Views'].mean()),
            'max_likes': int(df['Numero_Likes'].max()),
            'avg_likes': float(df['Numero_Likes'].mean())
        }

        # Distribución por país
        if 'Pais_Canal' in df.columns:
            stats['distribucion_paises'] = df['Pais_Canal'].value_counts().head(5).to_dict()

        return stats

    except Exception as e:
        print(f"Error generando estadísticas: {e}")
        stats['error'] = f"Error generando estadísticas: {str(e)}"
        return stats

def formatear_estadisticas_texto(stats):
    """Formatea las estadísticas en texto legible"""
    try:
        texto = f"📊 ESTADÍSTICAS DETALLADAS - {stats.get('palabra_clave', 'N/A')}\n\n"
        
        if 'error' in stats:
            texto += f"⚠️ ERROR: {stats['error']}\n\n"
            return texto
            
        # RESUMEN GENERAL
        texto += "="*50 + "\n"
        texto += "📈 RESUMEN GENERAL\n"
        texto += "="*50 + "\n"
        texto += f"🔢 Comentarios recopilados: {stats.get('comentarios_totales', 0):,}\n"
        texto += f"🎥 Videos analizados: {stats.get('videos_unicos', 0):,}\n"
        texto += f"👤 Autores únicos: {stats.get('autores_unicos', 0):,}\n\n"
        
        # DISTRIBUCIÓN TEMPORAL
        texto += "="*50 + "\n"
        texto += "📅 DISTRIBUCIÓN TEMPORAL\n"
        texto += "="*50 + "\n"
        
        if 'rango_fechas_videos' in stats:
            texto += f"📹 Videos publicados entre: {stats['rango_fechas_videos'].get('inicio', 'N/A')} y {stats['rango_fechas_videos'].get('fin', 'N/A')}\n"
        
        if 'rango_fechas_comentarios' in stats:
            texto += f"💬 Comentarios publicados entre: {stats['rango_fechas_comentarios'].get('inicio', 'N/A')} y {stats['rango_fechas_comentarios'].get('fin', 'N/A')}\n\n"
        
        if 'distribucion_meses_videos' in stats and stats['distribucion_meses_videos']:
            texto += "📅 Distribución mensual de videos (únicos):\n"
            for mes, cantidad in sorted(stats['distribucion_meses_videos'].items()):
                texto += f"   - {mes}: {cantidad} videos\n"
        
        if 'distribucion_meses_comentarios' in stats and stats['distribucion_meses_comentarios']:
            texto += "\n📅 Distribución mensual de comentarios:\n"
            for mes, cantidad in sorted(stats['distribucion_meses_comentarios'].items()):
                texto += f"   - {mes}: {cantidad} comentarios\n"
        
        texto += "\n"
        
        # TOP CANALES
        if 'top_canales' in stats and stats['top_canales']:
            texto += "="*50 + "\n"
            texto += "🏆 TOP CANALES\n"
            texto += "="*50 + "\n"
            for canal, cantidad in sorted(stats['top_canales'].items(), key=lambda x: x[1], reverse=True):
                texto += f"   - {canal}: {cantidad:,} comentarios\n"
            texto += "\n"
        
        # ESTADÍSTICAS DE ENGAGEMENT
        texto += "="*50 + "\n"
        texto += "📊 ESTADÍSTICAS DE ENGAGEMENT\n"
        texto += "="*50 + "\n"
        
        if 'likes_comentarios' in stats:
            texto += f"👍 Likes promedio por comentario: {stats['likes_comentarios'].get('promedio', 0):.1f}\n"
            texto += f"👑 Máximo likes en un comentario: {stats['likes_comentarios'].get('maximo', 0):,}\n"
            texto += f"📉 Mínimo likes en un comentario: {stats['likes_comentarios'].get('minimo', 0):,}\n"
            texto += f"📊 Mediana de likes por comentario: {stats['likes_comentarios'].get('mediana', 0):,}\n\n"
        
        if 'duracion_videos' in stats:
            texto += f"🎬 Duración promedio de videos: {stats['duracion_videos'].get('promedio_minutos', 0):.1f} minutos\n"
            texto += f"⏳ Duración máxima: {stats['duracion_videos'].get('maximo_minutos', 0):.1f} minutos\n"
            texto += f"⏱️ Duración mínima: {stats['duracion_videos'].get('minimo_minutos', 0):.1f} minutos\n\n"
        
        if 'videos_populares' in stats:
            texto += f"👀 Views promedio por video: {stats['videos_populares'].get('avg_views', 0):,.0f}\n"
            texto += f"👀 Views máximo: {stats['videos_populares'].get('max_views', 0):,.0f}\n"
            texto += f"❤️ Likes promedio por video: {stats['videos_populares'].get('avg_likes', 0):,.0f}\n"
            texto += f"❤️ Likes máximo: {stats['videos_populares'].get('max_likes', 0):,.0f}\n\n"
        
        # DISTRIBUCIÓN POR PAÍS
        if 'distribucion_paises' in stats and stats['distribucion_paises']:
            texto += "="*50 + "\n"
            texto += "🌎 DISTRIBUCIÓN POR PAÍS\n"
            texto += "="*50 + "\n"
            for pais, cantidad in sorted(stats['distribucion_paises'].items(), key=lambda x: x[1], reverse=True):
                texto += f"   - {pais if pais else 'Desconocido'}: {cantidad:,} comentarios\n"
        
        return texto
        
    except Exception as e:
        print(f"Error formateando estadísticas: {e}")
        return f"Error generando reporte de estadísticas: {str(e)}"

def generar_graficos(stats, palabra_clave):
    """Genera gráficos a partir de las estadísticas"""
    try:
        plt.style.use(GRAPH_STYLE)
        os.makedirs('graficos', exist_ok=True)
        
        # Gráfico 1: Distribución de videos por mes
        if 'distribucion_meses_videos' in stats and stats['distribucion_meses_videos']:
            fig1, ax1 = plt.subplots(figsize=GRAPH_SIZE)
            meses = list(stats['distribucion_meses_videos'].keys())
            cantidades = list(stats['distribucion_meses_videos'].values())
            
            ax1.bar(meses, cantidades, color=COLORS['primary'])
            ax1.set_title(f'Distribución de Videos por Mes - {palabra_clave}')
            ax1.set_xlabel('Mes')
            ax1.set_ylabel('Cantidad de Videos')
            plt.xticks(rotation=45)
            plt.tight_layout()
            plt.savefig(f'graficos/distribucion_videos_{palabra_clave}.png', bbox_inches='tight')
            plt.close(fig1)
        
        # Gráfico 2: Comentarios por video
        if 'comentarios_por_video' in stats and stats['comentarios_por_video']:
            fig2, ax2 = plt.subplots(figsize=GRAPH_SIZE)
            data = stats['comentarios_por_video']
            labels = ['Promedio', 'Mediana', '75%', 'Máximo']
            values = [data.get('mean', 0), data.get('50%', 0), data.get('75%', 0), data.get('max', 0)]
            
            ax2.bar(labels, values, color=[COLORS['secondary'], 'lightblue', 'orange', 'salmon'])
            ax2.set_title(f'Distribución de Comentarios por Video - {palabra_clave}')
            ax2.set_ylabel('Cantidad de Comentarios')
            plt.tight_layout()
            plt.savefig(f'graficos/comentarios_video_{palabra_clave}.png', bbox_inches='tight')
            plt.close(fig2)
        
        # Gráfico 3: Top canales
        if 'top_canales' in stats and stats['top_canales']:
            fig3, ax3 = plt.subplots(figsize=GRAPH_SIZE)
            canales = list(stats['top_canales'].keys())
            comentarios = list(stats['top_canales'].values())
            
            ax3.barh(canales, comentarios, color=COLORS['tertiary'])
            ax3.set_title(f'Top Canales por Comentarios - {palabra_clave}')
            ax3.set_xlabel('Cantidad de Comentarios')
            plt.tight_layout()
            plt.savefig(f'graficos/top_canales_{palabra_clave}.png', bbox_inches='tight')
            plt.close(fig3)
        
        print(f"Gráficos guardados en la carpeta 'graficos'")
        
    except Exception as e:
        print(f"Error generando gráficos: {e}")

def guardar_estadisticas(stats, palabra_clave):
    """Guarda las estadísticas en archivos JSON y TXT"""
    nombre_base = f"estadisticas_{palabra_clave}"
    
    try:
        # Convertir posibles objetos Period a string
        if 'distribucion_meses_videos' in stats:
            stats['distribucion_meses_videos'] = {
                str(k): v for k, v in stats['distribucion_meses_videos'].items()
            }
        
        if 'distribucion_meses_comentarios' in stats:
            stats['distribucion_meses_comentarios'] = {
                str(k): v for k, v in stats['distribucion_meses_comentarios'].items()
            }

        # Guardar en JSON
        with open(f"{nombre_base}.json", 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=4, ensure_ascii=False)
        
        # Guardar en TXT legible
        with open(f"{nombre_base}.txt", 'w', encoding='utf-8') as f:
            f.write(formatear_estadisticas_texto(stats))
        
        print(f"Estadísticas guardadas en {nombre_base}.json y {nombre_base}.txt")
        return f"{nombre_base}.json", f"{nombre_base}.txt"
        
    except Exception as e:
        print(f"Error guardando estadísticas: {e}")
        return None, None