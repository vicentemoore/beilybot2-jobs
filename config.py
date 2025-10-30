"""
Configuración del bot de Telegram para buscar empleos
"""
import os
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Token del bot de Telegram
TELEGRAM_TOKEN = "8045275992:AAFJfGIlxunrNEAg73iyy5c1h3SuPkukNSw"

# Chat ID donde se enviarán las notificaciones
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "1767872821")

# Configuración del scraping
SCRAPING_INTERVAL = int(os.getenv("SCRAPING_INTERVAL", 900))  # 15 minutos por defecto

# Sitios de empleos de Chile a monitorear
JOBS_SITES = {
    "computrabajo": "https://www.computrabajo.cl/empleos-en-santiago",
    "laborum": "https://www.laborum.cl/empleos",
    "bne": "https://www.bne.cl/ofertas-de-empleo",
}

# Palabras clave para filtrar empleos - Solo ingenierías
KEYWORDS = [
    "ingeniero",
    "ingeniería",
    "ingenieria",
]

# Filtrar por región
LOCATION_FILTER = "Región Metropolitana"

# Sitios activos (por ahora solo Laborum)
ACTIVE_SITES = ["laborum"]

# Configuración de la base de datos
DATABASE_PATH = "jobs.db"

# Usar Selenium para sitios con JavaScript dinámico
USE_SELENIUM = True
