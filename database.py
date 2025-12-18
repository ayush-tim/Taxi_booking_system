import sqlite3
import hashlib
from datetime import datetime
import os

class Database:
    def __init__(self):
        self.db_path = "taxi_booking.db"
        self.init_database()
    
    def init_database(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                phone TEXT NOT NULL,
                address TEXT NOT NULL,
                password TEXT NOT NULL,
                user_type TEXT NOT NULL CHECK(user_type IN ('customer', 'driver', 'admin')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Bookings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                driver_id INTEGER,
                pickup_location TEXT NOT NULL,
                dropoff_location TEXT NOT NULL,
                booking_date TEXT NOT NULL,
                booking_time TEXT NOT NULL,
                status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'assigned', 'completed', 'cancelled')),
                fare REAL DEFAULT 0.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (customer_id) REFERENCES users (id),
                FOREIGN KEY (driver_id) REFERENCES users (id)
            )
        ''')
        
        # Insert default admin if not exists
        cursor.execute("SELECT COUNT(*) FROM users WHERE user_type = 'admin'")
        if cursor.fetchone()[0] == 0:
            hashed_password = self.hash_password("admin123")
            cursor.execute('''
                INSERT INTO users (name, email, phone, address, password, user_type)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', ("System Admin", "admin@taxi.com", "1234567890", "System Address", hashed_password, "admin"))
        
        conn.commit()
        conn.close()
    
    def hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()
    
    def create_user(self, user_data):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            hashed_password = self.hash_password(user_data['password'])
            
            cursor.execute('''
                INSERT INTO users (name, email, phone, address, password, user_type)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (user_data['name'], user_data['email'], user_data['phone'],
                  user_data['address'], hashed_password, user_data['user_type']))
            
            conn.commit()
            user_id = cursor.lastrowid
            conn.close()
            return user_id
        except sqlite3.IntegrityError:
            return None
    
    def authenticate_user(self, email, password, user_type=None):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        hashed_password = self.hash_password(password)
        
        if user_type:
            cursor.execute('''
                SELECT * FROM users WHERE email = ? AND password = ? AND user_type = ?
            ''', (email, hashed_password, user_type))
        else:
            cursor.execute('''
                SELECT * FROM users WHERE email = ? AND password = ?
            ''', (email, hashed_password))
        
        user = cursor.fetchone()
        conn.close()
        
        if user:
            return dict(user)
        return None
    
    def create_booking(self, booking_data):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO bookings (customer_id, pickup_location, dropoff_location, booking_date, booking_time)
                VALUES (?, ?, ?, ?, ?)
            ''', (booking_data['customer_id'], booking_data['pickup_location'],
                  booking_data['dropoff_location'], booking_data['booking_date'],
                  booking_data['booking_time']))
            
            conn.commit()
            booking_id = cursor.lastrowid
            conn.close()
            return booking_id
        except Exception as e:
            print(f"Error creating booking: {e}")
            return None
    
    def get_customer_bookings(self, customer_id):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT b.*, u.name as driver_name 
            FROM bookings b 
            LEFT JOIN users u ON b.driver_id = u.id 
            WHERE b.customer_id = ?
            ORDER BY b.created_at DESC
        ''', (customer_id,))
        
        bookings = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return bookings
    
    def get_pending_bookings(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT b.*, u.name as customer_name 
            FROM bookings b 
            JOIN users u ON b.customer_id = u.id 
            WHERE b.status = 'pending'
            ORDER BY b.created_at DESC
        ''')
        
        bookings = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return bookings
    
    def get_available_drivers(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, name 
            FROM users 
            WHERE user_type = 'driver'
        ''')
        
        drivers = cursor.fetchall()
        conn.close()
        return drivers
    
    def assign_driver(self, booking_id, driver_id):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE bookings 
                SET driver_id = ?, status = 'assigned' 
                WHERE id = ? AND status = 'pending'
            ''', (driver_id, booking_id))
            
            conn.commit()
            success = cursor.rowcount > 0
            conn.close()
            return success
        except Exception as e:
            print(f"Error assigning driver: {e}")
            return False
    
    def get_driver_bookings(self, driver_id):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT b.*, u.name as customer_name 
            FROM bookings b 
            JOIN users u ON b.customer_id = u.id 
            WHERE b.driver_id = ? 
            ORDER BY b.booking_date DESC, b.booking_time DESC
        ''', (driver_id,))
        
        bookings = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return bookings
    
    def cancel_booking(self, booking_id, customer_id=None):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if customer_id:
                cursor.execute('''
                    UPDATE bookings 
                    SET status = 'cancelled' 
                    WHERE id = ? AND customer_id = ?
                ''', (booking_id, customer_id))
            else:
                cursor.execute('''
                    UPDATE bookings 
                    SET status = 'cancelled' 
                    WHERE id = ?
                ''', (booking_id,))
            
            conn.commit()
            success = cursor.rowcount > 0
            conn.close()
            return success
        except Exception as e:
            print(f"Error cancelling booking: {e}")
            return False