"""
Módulo para hacer scraping de sitios de empleos
"""
import requests
from bs4 import BeautifulSoup
import time
from typing import List, Dict
from datetime import datetime
import logging
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

logger = logging.getLogger(__name__)

class JobScraper:
    def __init__(self, keywords: List[str], use_selenium: bool = False):
        self.keywords = keywords
        self.use_selenium = use_selenium
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        self.max_retries = 3
        self.timeout = 15
        self.driver = None
        
        if use_selenium:
            self._init_selenium()
    
    def _init_selenium(self):
        """Inicializa el driver de Selenium"""
        try:
            chrome_options = Options()
            chrome_options.add_argument('--headless')  # Modo sin interfaz gráfica
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--disable-software-rasterizer')
            chrome_options.add_argument('--disable-extensions')
            chrome_options.add_argument('--single-process')  # Necesario para Heroku
            chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            
            # Obtener la ruta del driver
            import os
            driver_manager_path = ChromeDriverManager().install()
            
            # Buscar el ejecutable chromedriver (webdriver-manager puede devolver una ruta incorrecta)
            driver_path = None
            if os.path.isdir(driver_manager_path):
                # Buscar en el directorio
                for root, dirs, files in os.walk(driver_manager_path):
                    for file in files:
                        if file == 'chromedriver' or file.startswith('chromedriver-'):
                            full_path = os.path.join(root, file)
                            if os.access(full_path, os.X_OK) or full_path.endswith('chromedriver'):
                                driver_path = full_path
                                break
                    if driver_path:
                        break
            
            # Si no encontramos el driver, intentar usar la ruta directamente
            if not driver_path:
                driver_path = os.path.join(driver_manager_path, 'chromedriver')
                if not os.path.exists(driver_path):
                    # Último intento: buscar en el directorio padre
                    parent_dir = os.path.dirname(driver_manager_path)
                    driver_path = os.path.join(parent_dir, 'chromedriver')
            
            logger.info(f"Intentando usar driver en: {driver_path}")
            
            # Dar permisos de ejecución en macOS/Linux
            if os.path.exists(driver_path):
                os.chmod(driver_path, 0o755)
            
            # Usar el driver_path directamente si existe, sino dejar que selenium lo encuentre
            if os.path.exists(driver_path) and os.access(driver_path, os.X_OK):
                service = Service(driver_path)
                self.driver = webdriver.Chrome(service=service, options=chrome_options)
            else:
                # Dejar que selenium intente usar el driver del sistema
                self.driver = webdriver.Chrome(options=chrome_options)
            logger.info("Driver de Selenium inicializado correctamente")
        except Exception as e:
            logger.error(f"Error al inicializar Selenium: {e}")
            self.driver = None
    
    def _close_selenium(self):
        """Cierra el driver de Selenium"""
        if self.driver:
            try:
                self.driver.quit()
                self.driver = None
                logger.info("Driver de Selenium cerrado")
            except Exception as e:
                logger.error(f"Error al cerrar Selenium: {e}")
    
    def _make_request(self, url: str) -> requests.Response:
        """Hacer petición HTTP con reintentos"""
        for attempt in range(self.max_retries):
            try:
                response = requests.get(url, headers=self.headers, timeout=self.timeout)
                response.raise_for_status()
                return response
            except requests.exceptions.RequestException as e:
                logger.warning(f"Intento {attempt + 1} falló: {e}")
                if attempt == self.max_retries - 1:
                    raise
                time.sleep(2 ** attempt)  # Backoff exponencial
        return None
    
    def scrape_computrabajo(self) -> List[Dict]:
        """Scraping de Computrabajo"""
        jobs = []
        url = "https://www.computrabajo.cl/empleos-en-santiago"
        
        try:
            logger.info(f"Scraping Computrabajo: {url}")
            response = self._make_request(url)
            
            if not response:
                return jobs
                
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Nota: Los selectores deben ajustarse según la estructura HTML real del sitio
            # Estos son selectores de ejemplo que probablemente necesiten modificarse
            job_listings = soup.find_all('div', class_='bRS') or soup.find_all('article', class_='box_offer')
            
            if not job_listings:
                logger.warning("No se encontraron listados en Computrabajo con los selectores actuales")
                # Intentar selectores alternativos
                job_listings = soup.select('div[class*="offer"]') or soup.select('div[data-offer]')
            
            logger.info(f"Encontrados {len(job_listings)} listados en Computrabajo")
            
            for job in job_listings[:10]:  # Limitar a 10 resultados para pruebas
                try:
                    title_elem = job.find('h2') or job.find('h3') or job.find('a', class_='js-o-link')
                    link_elem = job.find('a', href=True)
                    company_elem = job.find('span', class_='iE') or job.find('span', class_='company')
                    
                    if title_elem and link_elem:
                        title = title_elem.get_text(strip=True)
                        link = link_elem.get('href', '')
                        company = company_elem.get_text(strip=True) if company_elem else "No especificado"
                        
                        # Si no hay keywords o contiene alguna keyword
                        if not self.keywords or any(keyword.lower() in title.lower() for keyword in self.keywords):
                            # Formatear link completo
                            if link and not link.startswith('http'):
                                link = f"https://www.computrabajo.cl{link}"
                            
                            jobs.append({
                                'title': title,
                                'company': company,
                                'location': 'Santiago, Chile',
                                'link': link,
                                'site': 'Computrabajo',
                                'posted_date': datetime.now().isoformat()
                            })
                except Exception as e:
                    logger.warning(f"Error procesando un empleo: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error scraping Computrabajo: {e}")
        
        return jobs
    
    def scrape_laborum(self, location_filter: str = None) -> List[Dict]:
        """Scraping de Laborum - Filtrado por ingenierías y Región Metropolitana"""
        jobs = []
        
        # Usar Selenium si está disponible
        if self.use_selenium and self.driver:
            return self._scrape_laborum_selenium(location_filter)
        
        # Fallback a método tradicional
        url = "https://www.laborum.cl/empleos"
        
        try:
            logger.info(f"Scraping Laborum: {url}")
            response = self._make_request(url)
            
            if not response:
                return jobs
                
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Buscar todos los listados de empleos
            job_listings = soup.find_all('div', class_='offer')
            
            if not job_listings:
                job_listings = soup.find_all('article') or soup.select('[data-offer]') or soup.find_all('div', class_='job-card')
            
            logger.info(f"Encontrados {len(job_listings)} listados en Laborum")
            
            for job in job_listings[:20]:
                try:
                    title_elem = job.find('h2') or job.find('h3') or job.find('a', class_='job-title')
                    title = title_elem.get_text(strip=True) if title_elem else None
                    
                    link_elem = job.find('a', href=True)
                    link = link_elem.get('href', '') if link_elem else None
                    
                    location_elem = job.find('span', class_='location') or job.find('div', class_='city')
                    location = location_elem.get_text(strip=True) if location_elem else None
                    
                    company_elem = job.find('span', class_='company') or job.find('div', class_='employer')
                    company = company_elem.get_text(strip=True) if company_elem else "No especificado"
                    
                    if title and link:
                        location_match = True
                        if location_filter and location:
                            location_match = location_filter.lower() in location.lower()
                        
                        keyword_match = not self.keywords or any(
                            keyword.lower() in title.lower() 
                            for keyword in self.keywords
                        )
                        
                        if location_match and keyword_match:
                            if not link.startswith('http'):
                                link = f"https://www.laborum.cl{link}"
                            
                            jobs.append({
                                'title': title,
                                'company': company,
                                'location': location or "No especificado",
                                'link': link,
                                'site': 'Laborum',
                                'posted_date': datetime.now().isoformat()
                            })
                except Exception as e:
                    logger.warning(f"Error procesando un empleo en Laborum: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error scraping Laborum: {e}")
        
        return jobs
    
    def _scrape_laborum_selenium(self, location_filter: str = None) -> List[Dict]:
        """Scraping de Laborum usando Selenium para contenido dinámico"""
        jobs = []
        # URL correcta: /en-region-metropolitana/empleos.html
        url = "https://www.laborum.cl/en-region-metropolitana/empleos.html"
        
        try:
            logger.info(f"Scraping Laborum con Selenium: {url}")
            
            self.driver.get(url)
            
            # Esperar a que cargue el contenido dinámico
            import time
            time.sleep(8)  # Esperar más tiempo para que cargue completamente
            logger.info("Esperando contenido dinámico...")
            
            # Obtener el HTML renderizado
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            # Buscar links de empleos en Laborum (la estructura usa links dentro de divs específicos)
            job_links = soup.select('a[href^="/empleos/"]')
            
            logger.info(f"Encontrados {len(job_links)} links de empleos")
            
            for link_elem in job_links[:20]:
                job = link_elem.parent  # Usar el padre como contenedor del empleo
                try:
                    # El link del empleo
                    link = link_elem.get('href', '')
                    
                    # Buscar el título (h2 dentro del link o de su contenedor)
                    title_elem = link_elem.find('h2')
                    if not title_elem:
                        # Buscar en el contenedor
                        title_elem = job.find('h2') or job.find('h3')
                    title = title_elem.get_text(strip=True) if title_elem else "Sin título"
                    
                    # Buscar empresa (está en un h3 con texto)
                    company_elems = job.find_all('h3')
                    company = "No especificado"
                    if company_elems:
                        for h3 in company_elems:
                            text = h3.get_text(strip=True)
                            # Evitar textos que no son empresas
                            if 'hace' not in text.lower() and len(text) < 100:
                                company = text
                                break
                    
                    # Buscar ubicación
                    location = "Región Metropolitana"  # Ya estamos en esa página
                    
                    if title and link:
                        # Filtrar por región
                        location_match = True
                        if location_filter and location:
                            location_match = location_filter.lower() in location.lower()
                        
                        # Filtrar por keywords
                        keyword_match = not self.keywords or any(
                            keyword.lower() in title.lower() 
                            for keyword in self.keywords
                        )
                        
                        if location_match and keyword_match:
                            # Formatear link
                            if link and not link.startswith('http'):
                                if link.startswith('/'):
                                    link = f"https://www.laborum.cl{link}"
                                else:
                                    link = f"https://www.laborum.cl/{link}"
                            
                            jobs.append({
                                'title': title[:200],  # Limitar tamaño
                                'company': company[:100] if company else "No especificado",
                                'location': location[:100] if location else "No especificado",
                                'link': link,
                                'site': 'Laborum',
                                'posted_date': datetime.now().isoformat()
                            })
                            
                except Exception as e:
                    logger.warning(f"Error procesando un empleo: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error en scraping Selenium de Laborum: {e}")
        
        logger.info(f"Total de empleos encontrados en Laborum: {len(jobs)}")
        return jobs
    
    def scrape_bne(self) -> List[Dict]:
        """Scraping de Bolsa Nacional de Empleo"""
        jobs = []
        url = "https://www.bne.cl/ofertas-de-empleo"
        
        try:
            logger.info(f"Scraping BNE: {url}")
            response = self._make_request(url)
            
            if not response:
                return jobs
                
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # TODO: Implementar scraping específico para BNE
            # Los selectores deben ajustarse según la estructura real del sitio
            logger.info("Scraping BNE - pendiente de implementación con selectores correctos")
        except Exception as e:
            logger.error(f"Error scraping BNE: {e}")
        
        return jobs
    
    def scrape_all_sites(self, location_filter: str = None, active_sites: List[str] = None) -> List[Dict]:
        """Scraping de sitios activos configurados"""
        all_jobs = []
        
        active_sites = active_sites or []
        
        if 'laborum' in active_sites:
            all_jobs.extend(self.scrape_laborum(location_filter=location_filter))
            time.sleep(1)  # Pausa para no saturar los servidores
        
        if 'computrabajo' in active_sites:
            all_jobs.extend(self.scrape_computrabajo())
            time.sleep(1)
        
        if 'bne' in active_sites:
            all_jobs.extend(self.scrape_bne())
            time.sleep(1)
        
        return all_jobs

