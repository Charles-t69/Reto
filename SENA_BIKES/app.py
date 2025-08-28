from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3
import datetime
from database import create_connection, init_database

app = Flask(__name__)
app.secret_key = 'sena_bikes_2024_secret_key'



def calcular_tarifa(precio_base, estrato, horas=1):
    """Calcula tarifa con descuento por estrato socioeconómico"""
    descuentos = {1: 0.10, 2: 0.10, 3: 0.05, 4: 0.05, 5: 0, 6: 0}
    descuento = descuentos.get(estrato, 0)
    return round(precio_base * horas * (1 - descuento), 2)

@app.route('/')
def index():
    """Página principal"""
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Sistema de autenticación"""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        connection = create_connection()
        if connection:
            cursor = connection.cursor()
            cursor.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password))
            user = cursor.fetchone()
            
            if user:
                session['user_id'] = user[0]
                session['username'] = user[1]
                session['es_admin'] = user[4]
                session['estrato'] = user[3]
                cursor.close()
                connection.close()
                return redirect(url_for('bikes'))
            
            cursor.close()
            connection.close()
        
        return render_template('login.html', error='Credenciales incorrectas')
    
    return render_template('login.html')

@app.route('/bikes')
def bikes():
    """Lista de bicicletas disponibles"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    connection = create_connection()
    if connection:
        cursor = connection.cursor()
        cursor.execute('SELECT * FROM bikes ORDER BY estado, marca')
        bikes = cursor.fetchall()
        cursor.close()
        connection.close()
        
        bikes_list = []
        for bike in bikes:
            bikes_list.append({
                'id': bike[0],
                'marca': bike[1],
                'color': bike[2],
                'estado': bike[3],
                'precio': bike[4],
                'ubicacion': bike[5]
            })
        
        return render_template('bikes.html', bikes=bikes_list, es_admin=session.get('es_admin'))
    
    return "Error de conexión a la base de datos"

@app.route('/rent/<int:bike_id>', methods=['POST'])
def rent_bike(bike_id):
    """Alquilar una bicicleta"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    horas = int(request.form.get('horas', 1))
    connection = create_connection()
    
    if connection:
        try:
            cursor = connection.cursor()
            
            cursor.execute('SELECT * FROM bikes WHERE id = ?', (bike_id,))
            bike = cursor.fetchone()
            
            cursor.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],))
            user = cursor.fetchone()
            
            if bike and bike[3] == 'disponible':  # bike[3] = estado
                tarifa = calcular_tarifa(bike[4], user[3], horas)  # bike[4] = precio, user[3] = estrato
                
                cursor.execute('UPDATE bikes SET estado = "alquilada" WHERE id = ?', (bike_id,))
                
                cursor.execute('''
                    INSERT INTO rentals (bike_id, user_id, inicio, costo)
                    VALUES (?, ?, ?, ?)
                ''', (bike_id, session['user_id'], datetime.datetime.now(), tarifa))
                
                connection.commit()
                
        except Exception as e:
            print(f"Error al alquilar bicicleta: {e}")
        finally:
            cursor.close()
            connection.close()
    
    return redirect(url_for('bikes'))

@app.route('/my_rentals')
def my_rentals():
    """Mis alquileres activos"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    connection = create_connection()
    if connection:
        cursor = connection.cursor()
        cursor.execute('''
            SELECT r.*, b.marca, b.color, b.precio 
            FROM rentals r 
            JOIN bikes b ON r.bike_id = b.id 
            WHERE r.user_id = ? AND r.fin IS NULL
        ''', (session['user_id'],))
        rentals = cursor.fetchall()
        cursor.close()
        connection.close()
        
        rentals_list = []
        for rental in rentals:
            rentals_list.append({
                'id': rental[0],
                'marca': rental[6],  # b.marca
                'color': rental[7],   # b.color
                'costo': rental[5]    # r.costo
            })
        
        return render_template('rental.html', rentals=rentals_list)
    
    return "Error de conexión"

@app.route('/return_bike/<int:rental_id>')
def return_bike(rental_id):
    """Devolver bicicleta alquilada"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    connection = create_connection()
    if connection:
        try:
            cursor = connection.cursor()
            
            cursor.execute('SELECT * FROM rentals WHERE id = ?', (rental_id,))
            rental = cursor.fetchone()
            
            if rental:
                cursor.execute('UPDATE bikes SET estado = "disponible" WHERE id = ?', (rental[1],))  # rental[1] = bike_id
                
                cursor.execute('UPDATE rentals SET fin = ? WHERE id = ?', 
                              (datetime.datetime.now(), rental_id))
                
                connection.commit()
                
        except Exception as e:
            print(f"Error al devolver bicicleta: {e}")
        finally:
            cursor.close()
            connection.close()
    
    return redirect(url_for('my_rentals'))

@app.route('/admin')
def admin():
    """Panel de administración"""
    if 'user_id' not in session or not session.get('es_admin'):
        return redirect(url_for('login'))
    
    connection = create_connection()
    if connection:
        cursor = connection.cursor()
        
        cursor.execute('''
            SELECT SUM(costo) as ganancias_mensuales 
            FROM rentals 
            WHERE strftime('%m', inicio) = strftime('%m', 'now')
            AND strftime('%Y', inicio) = strftime('%Y', 'now')
        ''')
        ganancias = cursor.fetchone()[0] or 0
        
        cursor.execute('''
            SELECT b.*, u.username 
            FROM bikes b 
            JOIN rentals r ON b.id = r.bike_id 
            JOIN users u ON r.user_id = u.id 
            WHERE r.fin IS NULL
        ''')
        bicicletas_alquiladas = cursor.fetchall()
        
        bikes_rented = []
        for bike in bicicletas_alquiladas:
            bikes_rented.append({
                'marca': bike[1],
                'color': bike[2],
                'username': bike[7]  # u.username
            })
        
        # Total bicicletas
        cursor.execute('SELECT COUNT(*) as total_bicicletas FROM bikes')
        total_bicicletas = cursor.fetchone()[0]
        
        cursor.close()
        connection.close()
        
        return render_template('admin.html', 
                             ganancias=ganancias,
                             bicicletas_alquiladas=bikes_rented,
                             total_bicicletas=total_bicicletas)
    
    return "Error de conexión"

@app.route('/events')
def events():
    """Eventos de ciclopaseo"""
    connection = create_connection()
    if connection:
        cursor = connection.cursor()
        cursor.execute('SELECT * FROM events ORDER BY fecha DESC')
        events = cursor.fetchall()
        cursor.close()
        connection.close()
        
        events_list = []
        for event in events:
            events_list.append({
                'nombre': event[1],
                'fecha': event[2],
                'ubicacion': event[3],
                'descripcion': event[4]
            })
        
        return render_template('events.html', events=events_list)
    
    return "Error de conexión"

@app.route('/logout')
def logout():
    """Cerrar sesión"""
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_database()
    app.run(debug=True, host='0.0.0.0', port=5000)