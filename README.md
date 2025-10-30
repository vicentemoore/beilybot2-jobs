# 🤖 BeilyBot2 - Bot de Búsqueda de Empleos para Chile

Bot de Telegram que busca y notifica automáticamente sobre nuevos empleos en sitios chilenos.

## 📋 Características

- 🔍 Búsqueda automática de empleos en Laborum
- 🔔 Notificaciones instantáneas de nuevos empleos
- 🔑 Sistema de palabras clave personalizado
- ⏰ Ejecución periódica configurable
- ⚡ Pulse cada 1 minuto para confirmar que está funcionando

## 🛠️ Instalación

1. **Instalar dependencias:**
```bash
pip3 install -r requirements.txt
```

2. **Configurar variables de entorno** (opcional):
- Edita `config.py` si necesitas cambiar la configuración

## 🚀 Uso

**Ejecutar el bot:**
```bash
python3 bot.py
```

## 📱 Comandos del Bot

- `/start` - Ver mensaje de bienvenida
- `/buscar` - Buscar empleos ahora
- `/keywords` - Ver palabras clave configuradas
- `/agregar <palabra>` - Agregar palabra clave

## 🏗️ Estructura del Proyecto

```
BeilyBot2/
├── bot.py              # Bot principal de Telegram
├── config.py           # Configuraciones
├── database.py         # Manejo de base de datos SQLite
├── scraper.py          # Web scraping de sitios de empleo
├── logging_config.py   # Configuración de logs
├── requirements.txt    # Dependencias
├── Procfile            # Configuración para Railway
├── runtime.txt         # Versión de Python
└── README.md           # Este archivo
```

## ⚠️ Aviso Legal

Este bot es para uso personal. Asegúrate de respetar los términos de servicio de los sitios web que estás scraping.

