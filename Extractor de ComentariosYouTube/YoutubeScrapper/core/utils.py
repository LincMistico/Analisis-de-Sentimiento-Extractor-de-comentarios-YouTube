from functools import wraps
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
import time
import pandas as pd
def handle_errors(func):
    """Decorador para manejar errores en métodos críticos"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            print(f"Error en {func.__name__}: {str(e)}")
            return None
    return wrapper

def obtener_meses_entre_fechas(fecha_inicio, fecha_fin):
    """Genera una lista de tuplas con los intervalos mensuales entre dos fechas"""
    meses = []
    current = fecha_inicio
    
    while current <= fecha_fin:
        next_month = current + relativedelta(months=1)
        mes_fin = min(next_month - timedelta(days=1), fecha_fin)
        meses.append((current, mes_fin))
        current = next_month
        
    return meses

def convertir_duracion(duracion_iso):
    """Convierte duración ISO 8601 a segundos"""
    try:
        return pd.Timedelta(duracion_iso).total_seconds()
    except:
        return 0

def pausar_por_cuota(quota_usage, quota_limit):
    """Pausa la ejecución cuando se alcanza el límite de cuota"""
    if quota_usage >= quota_limit * 0.9:
        wait_time = 3600  # 1 hora
        print(f"\n⚠️ Se ha alcanzado el 90% de la cuota. Pausando por {wait_time/60} minutos...")
        time.sleep(wait_time)
        return 0  # Resetear contador
    return quota_usage