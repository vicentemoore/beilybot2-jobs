"""
Bot principal de Telegram
"""
import asyncio
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from datetime import datetime
import config
from database import JobDatabase
from scraper import JobScraper
import time

# Configurar logging
from logging_config import setup_logging
setup_logging(log_level=logging.INFO, log_file='bot.log')
logger = logging.getLogger(__name__)

# Inicializar base de datos y scraper
db = JobDatabase(config.DATABASE_PATH)
scraper = JobScraper(config.KEYWORDS, use_selenium=config.USE_SELENIUM)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /start - Mensaje de bienvenida"""
    welcome_message = """
🤖 ¡Hola! Soy BeilyBot v2, tu asistente para buscar empleos en Chile.

Comandos disponibles:
/buscar - Buscar empleos ahora
/keywords - Ver palabras clave configuradas
/agregar <palabra> - Agregar palabra clave

El bot buscará empleos automáticamente cada {} minutos.

📌 Versión: 2.0
    """.format(config.SCRAPING_INTERVAL // 60)
    
    await update.message.reply_text(welcome_message)

async def buscar_empleos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /buscar - Buscar empleos manualmente"""
    await update.message.reply_text("🔍 Buscando empleos en Laborum...")
    
    try:
        jobs = scraper.scrape_all_sites(
            location_filter=config.LOCATION_FILTER,
            active_sites=config.ACTIVE_SITES
        )
        
        # Filtrar empleos nuevos
        new_jobs = []
        for job in jobs:
            if not db.job_exists(job['title'], job['link']):
                if db.add_job(**job):
                    new_jobs.append(job)
        
        if new_jobs:
            await update.message.reply_text(f"✅ Se encontraron {len(new_jobs)} empleos nuevos:")
            
            for job in new_jobs[:5]:  # Mostrar solo los primeros 5
                message = f"🆕 NUEVO EMPLEO EN {job['site'].upper()}\n\n🔗 {job['link']}"
                await update.message.reply_text(message)
                await asyncio.sleep(0.5)  # Pausa entre mensajes
        else:
            await update.message.reply_text("❌ No se encontraron empleos nuevos.")
            
    except Exception as e:
        logger.error(f"Error al buscar empleos: {e}")
        await update.message.reply_text("❌ Error al buscar empleos. Intenta más tarde.")

async def ver_keywords(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /keywords - Ver palabras clave"""
    keywords = db.get_keywords()
    
    if keywords:
        keywords_list = "\n".join([f"• {kw}" for kw in keywords])
        message = f"🔑 Palabras clave configuradas:\n{keywords_list}"
    else:
        message = "❌ No hay palabras clave configuradas. Usa /agregar para agregar una."
    
    await update.message.reply_text(message)

async def agregar_keyword(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /agregar - Agregar palabra clave"""
    if not context.args:
        await update.message.reply_text("❌ Uso: /agregar <palabra_clave>")
        return
    
    keyword = " ".join(context.args)
    db.add_keyword(keyword)
    await update.message.reply_text(f"✅ Palabra clave '{keyword}' agregada.")


async def enviar_notificacion(context: ContextTypes.DEFAULT_TYPE, mensaje: str):
    """Envía una notificación al chat configurado"""
    try:
        await context.bot.send_message(
            chat_id=config.TELEGRAM_CHAT_ID,
            text=mensaje
        )
    except Exception as e:
        logger.error(f"Error al enviar notificación: {e}")

async def enviar_pulse(context: ContextTypes.DEFAULT_TYPE):
    """Envía un mensaje de pulse cada 5 minutos para confirmar que el bot está funcionando"""
    try:
        await context.bot.send_message(
            chat_id=config.TELEGRAM_CHAT_ID,
            text="⚡ PULSE"
        )
        logger.info("Pulse enviado - Bot funcionando correctamente")
    except Exception as e:
        logger.error(f"Error al enviar pulse: {e}")

async def tarea_periodica(context: ContextTypes.DEFAULT_TYPE):
    """Tarea que se ejecuta periódicamente para buscar nuevos empleos"""
    logger.info("Iniciando búsqueda automática de empleos...")
    
    try:
        jobs = scraper.scrape_all_sites(
            location_filter=config.LOCATION_FILTER,
            active_sites=config.ACTIVE_SITES
        )
        new_jobs_count = 0
        
        for job in jobs:
            if not db.job_exists(job['title'], job['link']):
                if db.add_job(**job):
                    new_jobs_count += 1
                    
                    # Enviar notificación simple
                    message = f"🆕 NUEVO EMPLEO EN {job['site'].upper()}\n\n🔗 {job['link']}"
                    await enviar_notificacion(context, message)
                    await asyncio.sleep(1)  # Pausa entre notificaciones
        
        if new_jobs_count > 0:
            logger.info(f"Se encontraron {new_jobs_count} empleos nuevos")
        else:
            logger.info("No se encontraron empleos nuevos")
            
    except Exception as e:
        logger.error(f"Error en tarea periódica: {e}")

def main():
    """Función principal del bot"""
    # Crear aplicación
    application = Application.builder().token(config.TELEGRAM_TOKEN).build()
    
    # Eliminar webhooks antiguos si existen
    try:
        application.bot.delete_webhook(drop_pending_updates=True)
        logger.info("Webhooks eliminados")
    except Exception as e:
        logger.error(f"Error eliminando webhooks: {e}")
    
    # Registrar comandos
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("buscar", buscar_empleos))
    application.add_handler(CommandHandler("keywords", ver_keywords))
    application.add_handler(CommandHandler("agregar", agregar_keyword))
    
    # Configurar tarea periódica
    job_queue = application.job_queue
    logger.info(f"Job queue inicializada: {job_queue is not None}")
    
    if job_queue:
        logger.info("Configurando jobs...")
        
        # Pulse cada 1 minuto (60 segundos) para confirmar que el bot está funcionando
        job_pulse = job_queue.run_repeating(
            enviar_pulse,
            interval=60,  # 1 minuto
            first=10  # Enviar el primer pulse después de 10 segundos
        )
        logger.info(f"Job pulse configurado: {job_pulse}")
        
        # Tarea periódica de búsqueda de empleos
        job_search = job_queue.run_repeating(
            tarea_periodica,
            interval=config.SCRAPING_INTERVAL,
            first=10  # Iniciar después de 10 segundos
        )
        logger.info(f"Job search configurado: {job_search}")
    else:
        logger.error("Job queue no disponible!")
    
    # Iniciar el bot
    logger.info("Bot iniciado")
    
    try:
        application.run_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True  # Ignorar updates pendientes al iniciar
        )
    finally:
        # Cerrar Selenium al terminar el bot
        if scraper.use_selenium and scraper.driver:
            scraper._close_selenium()
            logger.info("Driver de Selenium cerrado")

if __name__ == '__main__':
    main()

