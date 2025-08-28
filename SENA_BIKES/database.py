import sqlite3
import os

def create_connection():
    """Crea conexión a SQLite (archivo .db) - NO requiere servidor"""
    try:
        connection = sqlite3.connect('sena_bikes.db')
        connection.row_factory = sqlite3.Row
        return connection
    except Exception as e:
        print(f"Error conectando a SQLite: {e}")
        return None

def init_database():
    """Inicializa la base de datos SQLite"""
    connection = create_connection()
    if connection is None:
        return
    
    cursor = connection.cursor()
    
    try:
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bikes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                marca TEXT NOT NULL,
                color TEXT NOT NULL,
                estado TEXT DEFAULT 'disponible',
                precio REAL NOT NULL,
                ubicacion TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                estrato INTEGER DEFAULT 3,
                es_admin BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS rentals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bike_id INTEGER,
                user_id INTEGER,
                inicio DATETIME,
                fin DATETIME,
                costo REAL,
                FOREIGN KEY (bike_id) REFERENCES bikes(id),
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                fecha DATETIME,
                ubicacion TEXT,
                descripcion TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute("SELECT COUNT(*) FROM bikes")
        if cursor.fetchone()[0] == 0:
            bikes = [
                ('Trek', 'Rojo', 'disponible', 5000, 'Sede Principal'),
                ('Specialized', 'Azul', 'disponible', 6000, 'Sede Norte'),
                ('Giant', 'Verde', 'disponible', 4500, 'Sede Sur'),
                ('Scott', 'Negro', 'disponible', 7000, 'Sede Centro'),
                ('Cannondale', 'Blanco', 'disponible', 5500, 'Sede Occidente')
            ]
            
            for bike in bikes:
                cursor.execute('''
                    INSERT INTO bikes (marca, color, estado, precio, ubicacion)
                    VALUES (?, ?, ?, ?, ?)
                ''', bike)
            
            users = [
                ('admin', 'admin123', 3, 1),
                ('user1', 'user123', 2, 0),
                ('user2', 'user123', 4, 0),
                ('maria', 'maria123', 1, 0)
            ]
            
            for user in users:
                cursor.execute('''
                    INSERT INTO users (username, password, estrato, es_admin)
                    VALUES (?, ?, ?, ?)
                ''', user)
            
            cursor.execute('''
                INSERT INTO events (nombre, fecha, ubicacion, descripcion)
                VALUES (?, ?, ?, ?)
            ''', ('Ciclopaseo SENA 2024', '2024-08-30 08:00:00', 'Parque Principal', 'Evento anual de ciclopaseo'))
        
        connection.commit()
        print("Base de datos SQLite inicializada correctamente")
        print("Archivo: sena_bikes.db creado")
        
    except Exception as e:
        print(f"Error inicializando base de datos: {e}")
    finally:
        cursor.close()
        connection.close()