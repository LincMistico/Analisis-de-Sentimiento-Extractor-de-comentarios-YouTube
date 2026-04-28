import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import DateEntry
from datetime import datetime
import threading
import time
import os

from core.scraper import YouTubeScraper
from core.stats import generar_estadisticas, guardar_estadisticas, generar_graficos
from config import COLUMNAS_DESEADAS

class YouTubeScraperApp:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Scraper 2024 - Recolección Mensual")
        self.scraper = YouTubeScraper()
        self.palabras_clave = []
        
        self.setup_ui()
        
    def setup_ui(self):
        frame = ttk.Frame(self.root, padding=10)
        frame.grid(row=0, column=0)

        # Frame para palabras clave
        frame_palabras = ttk.LabelFrame(frame, text="Palabras clave", padding=10)
        frame_palabras.grid(row=0, column=0, columnspan=2, pady=5, sticky="ew")
        
        self.listbox_palabras = tk.Listbox(frame_palabras, height=4)
        self.listbox_palabras.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        frame_botones_palabras = ttk.Frame(frame_palabras)
        frame_botones_palabras.pack(side=tk.RIGHT, padx=5)
        
        self.entry_palabra = ttk.Entry(frame_botones_palabras, width=20)
        self.entry_palabra.pack(pady=2)
        
        btn_agregar = ttk.Button(
            frame_botones_palabras, 
            text="Agregar", 
            command=self.agregar_palabra_clave
        )
        btn_agregar.pack(fill=tk.X, pady=2)
        
        btn_eliminar = ttk.Button(
            frame_botones_palabras, 
            text="Eliminar", 
            command=self.eliminar_palabra_clave
        )
        btn_eliminar.pack(fill=tk.X, pady=2)
        
        # Frame para fechas y parámetros
        frame_fechas = ttk.Frame(frame)
        frame_fechas.grid(row=1, column=0, columnspan=2, pady=5, sticky="ew")
        
        ttk.Label(frame_fechas, text="Fecha inicio:").grid(row=0, column=0)
        self.entry_fecha_inicio = DateEntry(frame_fechas, date_pattern="dd/mm/yyyy", width=12)
        self.entry_fecha_inicio.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(frame_fechas, text="Fecha fin:").grid(row=1, column=0)
        self.entry_fecha_fin = DateEntry(frame_fechas, date_pattern="dd/mm/yyyy", width=12)
        self.entry_fecha_fin.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(frame_fechas, text="Comentarios por palabra:").grid(row=2, column=0)
        self.entry_num_comentarios = ttk.Entry(frame_fechas, width=10)
        self.entry_num_comentarios.grid(row=2, column=1, padx=5, pady=5)

        # Frame para botones de acción
        frame_botones = ttk.Frame(frame)
        frame_botones.grid(row=3, column=0, columnspan=2, pady=10)
        
        btn_estimar = ttk.Button(
            frame_botones,
            text="Estimar capacidad",
            command=self.mostrar_estimacion,
            style='Accent.TButton'
        )
        btn_estimar.pack(side=tk.LEFT, padx=5)

        btn_iniciar = ttk.Button(
            frame_botones, 
            text="Iniciar recolección", 
            command=self.iniciar_recoleccion,
            style='Accent.TButton'
        )
        btn_iniciar.pack(side=tk.LEFT, padx=5)

        # Configurar estilo
        self.root.style = ttk.Style()
        self.root.style.configure('Accent.TButton', foreground='white', background='#0078d7')

    def agregar_palabra_clave(self):
        palabra = self.entry_palabra.get().strip()
        if palabra and palabra not in self.palabras_clave:
            self.palabras_clave.append(palabra)
            self.listbox_palabras.insert(tk.END, palabra)
            self.entry_palabra.delete(0, tk.END)

    def eliminar_palabra_clave(self):
        seleccion = self.listbox_palabras.curselection()
        if seleccion:
            index = seleccion[0]
            self.palabras_clave.pop(index)
            self.listbox_palabras.delete(index)

    def mostrar_estimacion(self):
        try:
            num_comentarios = int(self.entry_num_comentarios.get()) if self.entry_num_comentarios.get() else 1000
            estimacion = self.scraper.estimar_extraccion(num_comentarios)
            messagebox.showinfo("Estimación de capacidad", estimacion)
        except ValueError:
            messagebox.showerror("Error", "Por favor ingrese un número válido de comentarios")

    def iniciar_recoleccion(self):
        if not self.palabras_clave:
            messagebox.showerror("Error", "Debe agregar al menos una palabra clave.")
            return
            
        try:
            fecha_ini = datetime.strptime(self.entry_fecha_inicio.get(), "%d/%m/%Y")
            fecha_fin = datetime.strptime(self.entry_fecha_fin.get(), "%d/%m/%Y")
            num = int(self.entry_num_comentarios.get().strip())
            if num <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Por favor ingrese valores válidos.")
            return

        # Deshabilitar controles durante el procesamiento
        for widget in self.root.winfo_children():
            for w in widget.winfo_children():
                if isinstance(w, (ttk.Button, ttk.Entry, DateEntry)):
                    w.state(['disabled'])

        self.progress = ttk.Progressbar(
            self.root, 
            orient='horizontal', 
            length=300, 
            mode='determinate',
            maximum=len(self.palabras_clave)
        )
        self.progress.grid(row=4, column=0, columnspan=2, pady=10)

        threading.Thread(
            target=self.procesar_palabras_clave, 
            args=(fecha_ini, fecha_fin, num),
            daemon=True
        ).start()

    def procesar_palabras_clave(self, fecha_ini, fecha_fin, num_comentarios):
        tiempo_inicio = time.time()
        resultados = []
        
        for i, palabra in enumerate(self.palabras_clave):
            try:
                self.progress['value'] = i
                self.root.update()
                
                print(f"\n{'='*50}")
                print(f"Procesando palabra clave: {palabra}")
                print(f"{'='*50}\n")
                
                df = self.scraper.recolectar_comentarios_mensuales(palabra, fecha_ini, fecha_fin, num_comentarios)
                
                if df.empty:
                    resultados.append(f"{palabra}: No se encontraron comentarios")
                    continue
                    
                # Guardar resultados para esta palabra clave
                csv_original, csv_procesado = self.scraper.guardar_csv(df, palabra)
                stats = generar_estadisticas(df, palabra)
                json_stats, txt_stats = guardar_estadisticas(stats, palabra)
                generar_graficos(stats, palabra)
                
                if all([csv_original, csv_procesado, json_stats, txt_stats]):
                    resultados.append(
                        f"{palabra}:\n"
                        f"  - CSV: {os.path.abspath(csv_procesado)}\n"
                        f"  - Estadísticas: {os.path.abspath(txt_stats)}\n"
                    )
                else:
                    resultados.append(f"{palabra}: Error al guardar archivos")
                    
            except Exception as e:
                resultados.append(f"{palabra}: Error - {str(e)}")
                print(f"Error procesando {palabra}: {e}")
                
        self.progress['value'] = len(self.palabras_clave)
        self.mostrar_resultado_final(resultados, tiempo_inicio)
        
    def mostrar_resultado_final(self, resultados, tiempo_inicio):
        tiempo_fin = time.time()
        duracion = round(tiempo_fin - tiempo_inicio, 2)
        
        mensaje = "📊 Resultados de la recolección:\n\n"
        mensaje += "\n".join(resultados)
        mensaje += f"\n\n🕒 Tiempo total: {duracion} segundos"
        
        if self.root.winfo_exists():
            # Restaurar controles
            for widget in self.root.winfo_children():
                for w in widget.winfo_children():
                    if isinstance(w, (ttk.Button, ttk.Entry, DateEntry)):
                        w.state(['!disabled'])
            
            if hasattr(self, 'progress'):
                self.progress.grid_forget()
            
            messagebox.showinfo("Proceso completado", mensaje)