"""
Módulo para manejar la base de datos de empleos
"""
import sqlite3
import hashlib
from datetime import datetime
from typing import List, Dict, Optional

class JobDatabase:
    def __init__(self, db_path: str = "jobs.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Inicializa la base de datos con las tablas necesarias"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Tabla de empleos
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                company TEXT,
                location TEXT,
                link TEXT,
                site TEXT,
                posted_date TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabla de filtros/configuraciones del usuario
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_filters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT UNIQUE NOT NULL,
                active INTEGER DEFAULT 1
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_job(self, title: str, company: str, location: str, link: str, site: str, posted_date: str = None) -> bool:
        """
        Agrega un empleo a la base de datos si no existe
        Returns: True si el empleo es nuevo, False si ya existía
        """
        # Crear un ID único basado en el título y el link
        job_id = hashlib.md5(f"{title}{link}".encode()).hexdigest()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO jobs (job_id, title, company, location, link, site, posted_date)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (job_id, title, company, location, link, site, posted_date or datetime.now().isoformat()))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            # El empleo ya existe
            return False
        finally:
            conn.close()
    
    def get_all_jobs(self) -> List[Dict]:
        """Obtiene todos los empleos de la base de datos"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM jobs ORDER BY created_at DESC')
        jobs = [dict(row) for row in cursor.fetchall()]
        
        conn.close()
        return jobs
    
    def job_exists(self, title: str, link: str) -> bool:
        """Verifica si un empleo ya existe en la base de datos"""
        job_id = hashlib.md5(f"{title}{link}".encode()).hexdigest()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT 1 FROM jobs WHERE job_id = ?', (job_id,))
        exists = cursor.fetchone() is not None
        
        conn.close()
        return exists
    
    def add_keyword(self, keyword: str):
        """Agrega una palabra clave a los filtros"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('INSERT OR IGNORE INTO user_filters (keyword) VALUES (?)', (keyword,))
            conn.commit()
        finally:
            conn.close()
    
    def get_keywords(self) -> List[str]:
        """Obtiene todas las palabras clave activas"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT keyword FROM user_filters WHERE active = 1')
        keywords = [row[0] for row in cursor.fetchall()]
        
        conn.close()
        return keywords

