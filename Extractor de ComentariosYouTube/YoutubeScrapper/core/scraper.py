import os
import json
import time
import pandas as pd
import googleapiclient.discovery
import httplib2
from googleapiclient.errors import HttpError

from .utils import handle_errors, obtener_meses_entre_fechas, convertir_duracion, pausar_por_cuota
from .text_processing import procesar_dataframe
from config import API_KEY, COLUMNAS_DESEADAS, QUOTA_LIMIT

class YouTubeScraper:
    def __init__(self):
        self.api_key = "AIzaSyAxQGBGU0ZtcwYASevChgwtnLuqPPkxVcM"
        self.http = httplib2.Http(timeout=120)
        self.youtube = googleapiclient.discovery.build(
            "youtube", "v3", 
            developerKey=self.api_key, 
            http=self.http
        )
        self.columnas_deseadas = [
            "Comentario", "Autor", "Likes_Comentario", "Fecha_Publicacion_Comentario",
            "URL_Video", "Titulo_Video", "Descripcion_Video", "Tags", "Fecha_Publicacion_Video",
            "Categoria_ID", "Idioma", "Duracion", "Numero_Views", "Numero_Likes", 
            "Numero_Comentarios", "Pais_Canal", "Subscriptores_Canal", "Canal_Titulo"
        ]
        
        self.max_reintentos = 5  # Número máximo de reintentos por error

    @handle_errors
    def buscar_videos(self, palabra_clave, fecha_inicio, fecha_fin, max_resultados=500):
        """Busca videos en YouTube según parámetros dados""" 
        print(f"Buscando videos con: {palabra_clave} entre {fecha_inicio} y {fecha_fin}")
        try:
            results = self.youtube.search().list(
                q=palabra_clave,
                type="video",
                part="id,snippet",
                maxResults=max_resultados,
                order="viewCount",
                publishedAfter=fecha_inicio.isoformat("T") + "Z",
                publishedBefore=fecha_fin.isoformat("T") + "Z"
            ).execute()
            
            return [
                (item["id"]["videoId"], item["snippet"]["title"]) 
                for item in results.get("items", [])
            ]
        except Exception as e:
            print(f"Error buscando videos: {e}")
            return []
   

   
    '''def obtener_datos_canal(self, canal_id):
        """Obtiene metadatos de un canal de YouTube sin límite de cuota"""
        for intento in range(self.max_reintentos):
            try:
                response = self.youtube.channels().list(
                    part="snippet,statistics",
                    id=canal_id
                ).execute()
                
                if not response["items"]:
                    return {"Pais": "", "Subscriptores": "", "Titulo": ""}
                    
                c = response["items"][0]
                return {
                    "Pais": c.get("snippet", {}).get("country", ""),
                    "Subscriptores": c.get("statistics", {}).get("subscriberCount", ""),
                    "Titulo": c.get("snippet", {}).get("title", "")
                }
                
            except HttpError as e:
                if e.resp.status == 403 and 'quotaExceeded' in str(e):
                    print(f"Cuota excedida al obtener canal {canal_id} (intento {intento+1}). Esperando 5 minutos...")
                    time.sleep(300)
                    continue
                print(f"Error HTTP obteniendo canal {canal_id}: {e}")
                return {"Pais": "", "Subscriptores": "", "Titulo": ""}
                
            except Exception as e:
                print(f"Error general obteniendo canal {canal_id} (intento {intento+1}): {e}")
                if intento == self.max_reintentos - 1:
                    return {"Pais": "", "Subscriptores": "", "Titulo": ""}
                time.sleep(10)
        
        return {"Pais": "", "Subscriptores": "", "Titulo": ""}'''
    @handle_errors
    def obtener_datos_canal(self, canal_id):
        try:
            response = self.youtube.channels().list(
                part="snippet,statistics",
                id=canal_id
            ).execute()
            
            if not response["items"]:
                return {"Pais": "", "Subscriptores": "", "Titulo": ""}
                
            c = response["items"][0]
            return {
                "Pais": c.get("snippet", {}).get("country", ""),
                "Subscriptores": c.get("statistics", {}).get("subscriberCount", ""),
                "Titulo": c.get("snippet", {}).get("title", "")
            }
        except Exception as e:
            print(f"Error obteniendo datos del canal {canal_id}: {e}")
            return {"Pais": "", "Subscriptores": "", "Titulo": ""}

    
    @handle_errors
    def obtener_metadata_video(self, video_id):
        """Obtiene metadatos detallados de un video sin límite de cuota"""
        for intento in range(self.max_reintentos):
            try:
                video_resp = self.youtube.videos().list(
                    part="snippet,statistics,contentDetails", 
                    id=video_id
                ).execute()
                
                if not video_resp["items"]:
                    return {}
                    
                v = video_resp["items"][0]
                snippet = v.get("snippet", {})
                stats = v.get("statistics", {})
                content = v.get("contentDetails", {})

                # Obtenemos datos del canal con reintentos automáticos
                canal_id = snippet.get("channelId", "")
                canal_data = self.obtener_datos_canal(canal_id) if canal_id else {
                    "Pais": "", 
                    "Subscriptores": "",
                    "Titulo": snippet.get("channelTitle", "")
                }

                return {
                    "Titulo_Video": snippet.get("title", ""),
                    "Descripcion_Video": snippet.get("description", ""),
                    "Tags": ", ".join(snippet.get("tags", [])) if isinstance(snippet.get("tags", []), list) else "",
                    "Fecha_Publicacion_Video": snippet.get("publishedAt", ""),
                    "Categoria_ID": str(snippet.get("categoryId", "")),
                    "Idioma": snippet.get("defaultLanguage", snippet.get("defaultAudioLanguage", "")),
                    "Duracion": content.get("duration", ""),
                    "Numero_Views": stats.get("viewCount", "0"),
                    "Numero_Likes": stats.get("likeCount", "0"),
                    "Numero_Comentarios": stats.get("commentCount", "0"),
                    "Pais_Canal": canal_data.get("Pais", ""),
                    "Subscriptores_Canal": canal_data.get("Subscriptores", ""),
                    "Canal_Titulo": canal_data.get("Titulo", "")
                }
                
                
            except Exception as e:
                print(f"Error obteniendo metadata del video {video_id}: {e}")
            return {}
        
        return {}

    
    @handle_errors
    def obtener_comentarios(self, video_id, fecha_inicio, fecha_fin, max_comentarios=5000):
        comentarios = []
        token = None
        metadata_video = self.obtener_metadata_video(video_id) or {}

        while len(comentarios) < max_comentarios:
            try:
                results = self.youtube.commentThreads().list(
                    part="snippet",
                    videoId=video_id,
                    textFormat="plainText",
                    maxResults=min(100, max_comentarios - len(comentarios)),
                    pageToken=token
                ).execute()

                for item in results.get("items", []):
                    try:
                        c = item.get("snippet", {}).get("topLevelComment", {}).get("snippet", {})
                        fecha_com = c.get("publishedAt", "")
                        
                        if fecha_inicio.isoformat() <= fecha_com <= fecha_fin.isoformat():
                            comentario = {
                                "Comentario": c.get("textDisplay", ""),
                                "Autor": c.get("authorDisplayName", ""),
                                "Likes_Comentario": c.get("likeCount", 0),
                                "Fecha_Publicacion_Comentario": c.get("publishedAt", ""),
                                "URL_Video": f"https://www.youtube.com/watch?v={video_id}"
                            }
                            comentario.update(metadata_video)
                            comentarios.append(comentario)
                    except Exception as e:
                        print(f"Error procesando comentario individual: {e}")
                        continue

                token = results.get("nextPageToken")
                if not token:
                    break

            except Exception as e:
                print(f"Error obteniendo comentarios del video {video_id}: {e}")
                break

        return comentarios


    
    @handle_errors
    def recolectar_comentarios_mensuales(self, palabra_clave, fecha_inicio, fecha_fin, total=2500):
        """Recolecta comentarios sin límite hasta agotar resultados o capacidad"""
        todos_comentarios = []
        meses = obtener_meses_entre_fechas(fecha_inicio, fecha_fin)
        
        if not meses:
            return pd.DataFrame()
            
        print(f"\n{'='*50}")
        print(f"Iniciando recolección ilimitada para '{palabra_clave}'")
        print(f"Periodo: {fecha_inicio} a {fecha_fin}")
        print(f"{'='*50}\n")
        
        for mes_inicio, mes_fin in meses:
            print(f"\nRecolectando para {mes_inicio.strftime('%Y-%m')} a {mes_fin.strftime('%Y-%m')}")
            
            videos = self.buscar_videos(palabra_clave, mes_inicio, mes_fin) or []
            
            for vid_id, title in videos:
                print(f"  - Video: {title[:50]}...")
                
                try:
                    comentarios = self.obtener_comentarios(
                        vid_id, 
                        mes_inicio, 
                        mes_fin, 
                        max_comentarios=float('inf')  # Sin límite
                    )
                    
                    if comentarios:
                        todos_comentarios.extend(comentarios)
                        print(f"    Comentarios obtenidos: {len(comentarios)} (total acumulado: {len(todos_comentarios)})")
                    else:
                        print("    No se encontraron comentarios válidos en este video")
                
                except Exception as e:
                    print(f"    Error procesando video: {e}")
                    continue
        
        return pd.DataFrame(todos_comentarios) if todos_comentarios else pd.DataFrame()

    @handle_errors
    def guardar_csv(self, df, palabra_clave):
        """Guarda los datos en archivos CSV, acumulando información si el archivo ya existe"""
        try:
            for col in self.columnas_deseadas:
                if col not in df.columns:
                    df[col] = ""
            
            df = df[self.columnas_deseadas]
            nombre_base = f"comentarios_{palabra_clave}"
            
            # Guardar CSV original
            nombre_csv = f"{nombre_base}.csv"
            
            # Verificar si el archivo ya existe
            if os.path.exists(nombre_csv):
                # Cargar datos existentes
                df_existente = pd.read_csv(nombre_csv)
                # Combinar con nuevos datos
                df_combinado = pd.concat([df_existente, df], ignore_index=True)
                # Eliminar duplicados (basado en Comentario + Autor + Fecha_Publicacion_Comentario)
                df_combinado = df_combinado.drop_duplicates(
                    subset=['Comentario', 'Autor', 'Fecha_Publicacion_Comentario'],
                    keep='last'
                )
                print(f"Se encontró archivo existente con {len(df_existente)} registros. Añadiendo {len(df)} nuevos.")
            else:
                df_combinado = df
                print("No se encontró archivo existente. Creando uno nuevo.")
            
            # Guardar CSV combinado
            df_combinado.to_csv(nombre_csv, index=False, encoding="utf-8")
            print(f"CSV guardado como: {nombre_csv} (Total registros: {len(df_combinado)})")
            
            # Procesar y guardar CSV limpio
            nombre_procesado = f"{nombre_base}_procesado.csv"
            
            # Verificar si el archivo procesado ya existe
            if os.path.exists(nombre_procesado):
                df_procesado_existente = pd.read_csv(nombre_procesado)
                df_procesado_nuevo = procesar_dataframe(df.copy(), ['Comentario', 'Titulo_Video', 'Descripcion_Video', 'Tags'])
                df_procesado_combinado = pd.concat([df_procesado_existente, df_procesado_nuevo], ignore_index=True)
                df_procesado_combinado = df_procesado_combinado.drop_duplicates(
                    subset=['Comentario', 'Autor', 'Fecha_Publicacion_Comentario'],
                    keep='last'
                )
                print(f"Se encontró archivo procesado existente con {len(df_procesado_existente)} registros.")
            else:
                df_procesado_combinado = procesar_dataframe(df_combinado.copy(), ['Comentario', 'Titulo_Video', 'Descripcion_Video', 'Tags'])
            
            # Guardar CSV procesado combinado
            df_procesado_combinado.to_csv(nombre_procesado, index=False, encoding="utf-8")
            print(f"CSV procesado guardado como: {nombre_procesado} (Total registros: {len(df_procesado_combinado)})")
            
            return nombre_csv, nombre_procesado
            
        except Exception as e:
            print(f"Error al guardar CSVs: {e}")
            return None, None