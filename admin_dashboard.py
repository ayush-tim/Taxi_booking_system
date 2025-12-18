import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import hashlib
from datetime import datetime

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
        
        # Insert demo customer
        cursor.execute("SELECT COUNT(*) FROM users WHERE email = 'customer@test.com'")
        if cursor.fetchone()[0] == 0:
            hashed_password = self.hash_password("password123")
            cursor.execute('''
                INSERT INTO users (name, email, phone, address, password, user_type)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', ("Demo Customer", "customer@test.com", "9876543210", "Kathmandu", hashed_password, "customer"))
        
        # Insert demo driver
        cursor.execute("SELECT COUNT(*) FROM users WHERE email = 'driver@test.com'")
        if cursor.fetchone()[0] == 0:
            hashed_password = self.hash_password("password123")
            cursor.execute('''
                INSERT INTO users (name, email, phone, address, password, user_type)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', ("Demo Driver", "driver@test.com", "9876543211", "Lalitpur", hashed_password, "driver"))
        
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

class AuthSystem:
    def __init__(self, database):
        self.db = database
    
    def register(self, user_data):
        if not all([user_data['name'], user_data['email'], user_data['password']]):
            return False, "All fields are required"
        
        if '@' not in user_data['email']:
            return False, "Invalid email format"
        
        if len(user_data['password']) < 6:
            return False, "Password must be at least 6 characters"
        
        user_id = self.db.create_user(user_data)
        if user_id:
            return True, "Registration successful"
        else:
            return False, "Email already exists"
    
    def login(self, email, password, user_type=None):
        user = self.db.authenticate_user(email, password, user_type)
        if user:
            return True, user
        else:
            return False, "Invalid credentials or user type mismatch"

class CustomerDashboard:
    def __init__(self, root, db, user, logout_callback):
        self.root = root
        self.db = db
        self.user = user
        self.logout_callback = logout_callback
        self.setup_ui()
    
    def setup_ui(self):
        self.clear_screen()
        
        main_container = tk.Frame(self.root, bg='#1a1a1a')
        main_container.pack(expand=True, fill='both', padx=20, pady=20)
        
        header_frame = tk.Frame(main_container, bg='#1a1a1a')
        header_frame.pack(fill='x', pady=(0, 20))
        
        welcome_label = tk.Label(header_frame, 
                               text=f"👋 Welcome, {self.user['name']}!",
                               font=('Arial', 20, 'bold'),
                               fg='#00ff88',
                               bg='#1a1a1a')
        welcome_label.pack(side='left')
        
        logout_btn = tk.Button(header_frame, text="🚪 Logout",
                              font=('Arial', 10, 'bold'),
                              bg='#ff6b6b', fg='#1a1a1a',
                              padx=15, pady=5,
                              command=self.logout_callback)
        logout_btn.pack(side='right')
        
        self.setup_tabs(main_container)
    
    def setup_tabs(self, parent):
        style = ttk.Style()
        style.configure('TNotebook', background='#1a1a1a')
        style.configure('TNotebook.Tab', font=('Arial', 11, 'bold'))
        
        notebook = ttk.Notebook(parent)
        notebook.pack(expand=True, fill='both')
        
        book_frame = tk.Frame(notebook, bg='#1a1a1a')
        notebook.add(book_frame, text='🚖 Book Taxi')
        
        bookings_frame = tk.Frame(notebook, bg='#1a1a1a')
        notebook.add(bookings_frame, text='📋 My Bookings')
        
        self.setup_book_taxi_tab(book_frame)
        self.setup_my_bookings_tab(bookings_frame)
    
    def setup_book_taxi_tab(self, parent):
        card = tk.Frame(parent, bg='#2d2d2d', relief='raised', bd=1)
        card.pack(expand=True, fill='both', padx=50, pady=30)
        
        content_frame = tk.Frame(card, bg='#2d2d2d')
        content_frame.pack(expand=True, fill='both', padx=30, pady=30)
        
        tk.Label(content_frame, text="🚕 Book Your Ride",
                font=('Arial', 18, 'bold'),
                fg='#00ff88',
                bg='#2d2d2d').pack(pady=(0, 20))
        
        form_frame = tk.Frame(content_frame, bg='#2d2d2d')
        form_frame.pack(expand=True)
        
        labels = ["📍 Pickup Location:", "🎯 Dropoff Location:", "📅 Date (YYYY-MM-DD):", "⏰ Time (HH:MM):"]
        self.entries = {}
        
        for i, label in enumerate(labels):
            tk.Label(form_frame, text=label,
                    font=('Arial', 12, 'bold'),
                    fg='#ffffff',
                    bg='#2d2d2d').grid(row=i, column=0, sticky='w', pady=10)
            
            entry = tk.Entry(form_frame, font=('Arial', 12),
                           width=30, bg='#3d3d3d', fg='#ffffff',
                           insertbackground='white')
            entry.grid(row=i, column=1, padx=10, pady=10)
            self.entries[label] = entry
        
        book_btn = tk.Button(form_frame, text="🚀 Book Now",
                            font=('Arial', 14, 'bold'),
                            bg='#00ff88', fg='#1a1a1a',
                            padx=30, pady=12,
                            command=self.book_taxi)
        book_btn.grid(row=4, column=0, columnspan=2, pady=30)
    
    def setup_my_bookings_tab(self, parent):
        card = tk.Frame(parent, bg='#2d2d2d', relief='raised', bd=1)
        card.pack(expand=True, fill='both', padx=50, pady=30)
        
        content_frame = tk.Frame(card, bg='#2d2d2d')
        content_frame.pack(expand=True, fill='both', padx=20, pady=20)
        
        tk.Label(content_frame, text="📋 My Bookings",
                font=('Arial', 18, 'bold'),
                fg='#00ff88',
                bg='#2d2d2d').pack(pady=(0, 20))
        
        columns = ('ID', 'Pickup', 'Dropoff', 'Date', 'Time', 'Status', 'Driver')
        self.bookings_tree = ttk.Treeview(content_frame, columns=columns, show='headings', height=12)
        
        for col in columns:
            self.bookings_tree.heading(col, text=col)
            self.bookings_tree.column(col, width=120)
        
        self.bookings_tree.pack(expand=True, fill='both')
        
        cancel_btn = tk.Button(content_frame, text="❌ Cancel Booking",
                              font=('Arial', 11, 'bold'),
                              bg='#ff6b6b', fg='#1a1a1a',
                              padx=20, pady=8,
                              command=self.cancel_booking)
        cancel_btn.pack(pady=10)
        
        self.load_bookings()
    
    def book_taxi(self):
        pickup = self.entries["📍 Pickup Location:"].get()
        dropoff = self.entries["🎯 Dropoff Location:"].get()
        date = self.entries["📅 Date (YYYY-MM-DD):"].get()
        time = self.entries["⏰ Time (HH:MM):"].get()
        
        if not all([pickup, dropoff, date, time]):
            messagebox.showerror("Error", "❌ Please fill all fields!")
            return
        
        try:
            datetime.strptime(date, '%Y-%m-%d')
            datetime.strptime(time, '%H:%M')
        except ValueError:
            messagebox.showerror("Error", "❌ Invalid date or time format!\nUse YYYY-MM-DD and HH:MM")
            return
        
        booking_data = {
            'customer_id': self.user['id'],
            'pickup_location': pickup,
            'dropoff_location': dropoff,
            'booking_date': date,
            'booking_time': time
        }
        
        booking_id = self.db.create_booking(booking_data)
        if booking_id:
            messagebox.showinfo("Success", "🎉 Taxi booked successfully!")
            for entry in self.entries.values():
                entry.delete(0, tk.END)
            self.load_bookings()
        else:
            messagebox.showerror("Error", "❌ Failed to book taxi!")
    
    def load_bookings(self):
        for item in self.bookings_tree.get_children():
            self.bookings_tree.delete(item)
        
        bookings = self.db.get_customer_bookings(self.user['id'])
        for booking in bookings:
            self.bookings_tree.insert('', 'end', values=(
                booking['id'],
                booking['pickup_location'],
                booking['dropoff_location'],
                booking['booking_date'],
                booking['booking_time'],
                booking['status'].upper(),
                booking.get('driver_name', 'Not assigned')
            ))
    
    def cancel_booking(self):
        selected = self.bookings_tree.selection()
        if not selected:
            messagebox.showerror("Error", "❌ Please select a booking to cancel!")
            return
        
        booking_id = self.bookings_tree.item(selected[0])['values'][0]
        
        if messagebox.askyesno("Confirm", "Are you sure you want to cancel this booking?"):
            if self.db.cancel_booking(booking_id, self.user['id']):
                messagebox.showinfo("Success", "✅ Booking cancelled successfully!")
                self.load_bookings()
            else:
                messagebox.showerror("Error", "❌ Failed to cancel booking!")
    
    def clear_screen(self):
        for widget in self.root.winfo_children():
            widget.destroy()

class DriverDashboard:
    def __init__(self, root, db, user, logout_callback):
        self.root = root
        self.db = db
        self.user = user
        self.logout_callback = logout_callback
        self.setup_ui()
    
    def setup_ui(self):
        self.clear_screen()
        
        main_container = tk.Frame(self.root, bg='#1a1a1a')
        main_container.pack(expand=True, fill='both', padx=20, pady=20)
        
        header_frame = tk.Frame(main_container, bg='#1a1a1a')
        header_frame.pack(fill='x', pady=(0, 20))
        
        welcome_label = tk.Label(header_frame, 
                               text=f"🚗 Welcome, Driver {self.user['name']}!",
                               font=('Arial', 20, 'bold'),
                               fg='#00ff88',
                               bg='#1a1a1a')
        welcome_label.pack(side='left')
        
        logout_btn = tk.Button(header_frame, text="🚪 Logout",
                              font=('Arial', 10, 'bold'),
                              bg='#ff6b6b', fg='#1a1a1a',
                              padx=15, pady=5,
                              command=self.logout_callback)
        logout_btn.pack(side='right')
        
        card = tk.Frame(main_container, bg='#2d2d2d', relief='raised', bd=1)
        card.pack(expand=True, fill='both', padx=50, pady=30)
        
        content_frame = tk.Frame(card, bg='#2d2d2d')
        content_frame.pack(expand=True, fill='both', padx=20, pady=20)
        
        tk.Label(content_frame, text="📋 Your Assigned Trips",
                font=('Arial', 18, 'bold'),
                fg='#00ff88',
                bg='#2d2d2d').pack(pady=(0, 20))
        
        columns = ('ID', 'Customer', 'Pickup', 'Dropoff', 'Date', 'Time', 'Status')
        self.trips_tree = ttk.Treeview(content_frame, columns=columns, show='headings', height=15)
        
        for col in columns:
            self.trips_tree.heading(col, text=col)
            self.trips_tree.column(col, width=120)
        
        self.trips_tree.pack(expand=True, fill='both')
        
        self.load_trips()
    
    def load_trips(self):
        for item in self.trips_tree.get_children():
            self.trips_tree.delete(item)
        
        trips = self.db.get_driver_bookings(self.user['id'])
        for trip in trips:
            self.trips_tree.insert('', 'end', values=(
                trip['id'],
                trip['customer_name'],
                trip['pickup_location'],
                trip['dropoff_location'],
                trip['booking_date'],
                trip['booking_time'],
                trip['status'].upper()
            ))
    
    def clear_screen(self):
        for widget in self.root.winfo_children():
            widget.destroy()

class AdminDashboard:
    def __init__(self, root, db, user, logout_callback):
        self.root = root
        self.db = db
        self.user = user
        self.logout_callback = logout_callback
        self.setup_ui()
    
    def setup_ui(self):
        self.clear_screen()
        
        main_container = tk.Frame(self.root, bg='#1a1a1a')
        main_container.pack(expand=True, fill='both', padx=20, pady=20)
        
        header_frame = tk.Frame(main_container, bg='#1a1a1a')
        header_frame.pack(fill='x', pady=(0, 20))
        
        welcome_label = tk.Label(header_frame, 
                               text=f"⚡ Welcome, Admin {self.user['name']}!",
                               font=('Arial', 20, 'bold'),
                               fg='#00ff88',
                               bg='#1a1a1a')
        welcome_label.pack(side='left')
        
        logout_btn = tk.Button(header_frame, text="🚪 Logout",
                              font=('Arial', 10, 'bold'),
                              bg='#ff6b6b', fg='#1a1a1a',
                              padx=15, pady=5,
                              command=self.logout_callback)
        logout_btn.pack(side='right')
        
        self.setup_tabs(main_container)
    
    def setup_tabs(self, parent):
        style = ttk.Style()
        style.configure('TNotebook', background='#1a1a1a')
        style.configure('TNotebook.Tab', font=('Arial', 11, 'bold'))
        
        notebook = ttk.Notebook(parent)
        notebook.pack(expand=True, fill='both')
        
        pending_frame = tk.Frame(notebook, bg='#1a1a1a')
        notebook.add(pending_frame, text='📋 Pending Bookings')
        
        all_bookings_frame = tk.Frame(notebook, bg='#1a1a1a')
        notebook.add(all_bookings_frame, text='📊 All Bookings')
        
        self.setup_pending_bookings_tab(pending_frame)
        self.setup_all_bookings_tab(all_bookings_frame)
    
    def setup_pending_bookings_tab(self, parent):
        card = tk.Frame(parent, bg='#2d2d2d', relief='raised', bd=1)
        card.pack(expand=True, fill='both', padx=50, pady=30)
        
        content_frame = tk.Frame(card, bg='#2d2d2d')
        content_frame.pack(expand=True, fill='both', padx=20, pady=20)
        
        tk.Label(content_frame, text="⏳ Pending Bookings - Assign Drivers",
                font=('Arial', 18, 'bold'),
                fg='#00ff88',
                bg='#2d2d2d').pack(pady=(0, 20))
        
        columns = ('ID', 'Customer', 'Pickup', 'Dropoff', 'Date', 'Time')
        self.pending_tree = ttk.Treeview(content_frame, columns=columns, show='headings', height=12)
        
        for col in columns:
            self.pending_tree.heading(col, text=col)
            self.pending_tree.column(col, width=140)
        
        self.pending_tree.pack(expand=True, fill='both', pady=(0, 20))
        
        assign_frame = tk.Frame(content_frame, bg='#2d2d2d')
        assign_frame.pack(fill='x', pady=10)
        
        tk.Label(assign_frame, text="Select Driver:",
                font=('Arial', 11, 'bold'),
                fg='#ffffff',
                bg='#2d2d2d').pack(side='left', padx=(0, 10))
        
        self.driver_var = tk.StringVar()
        self.driver_combo = ttk.Combobox(assign_frame, textvariable=self.driver_var,
                                        state='readonly', width=25)
        self.driver_combo.pack(side='left', padx=(0, 20))
        
        assign_btn = tk.Button(assign_frame, text="🚗 Assign Driver",
                              font=('Arial', 11, 'bold'),
                              bg='#00ff88', fg='#1a1a1a',
                              padx=20, pady=8,
                              command=self.assign_driver)
        assign_btn.pack(side='left')
        
        self.load_pending_bookings()
        self.load_available_drivers()
    
    def setup_all_bookings_tab(self, parent):
        card = tk.Frame(parent, bg='#2d2d2d', relief='raised', bd=1)
        card.pack(expand=True, fill='both', padx=50, pady=30)
        
        content_frame = tk.Frame(card, bg='#2d2d2d')
        content_frame.pack(expand=True, fill='both', padx=20, pady=20)
        
        tk.Label(content_frame, text="📊 All Bookings Overview",
                font=('Arial', 18, 'bold'),
                fg='#00ff88',
                bg='#2d2d2d').pack(pady=(0, 20))
        
        columns = ('ID', 'Customer', 'Driver', 'Pickup', 'Dropoff', 'Date', 'Time', 'Status')
        self.all_bookings_tree = ttk.Treeview(content_frame, columns=columns, show='headings', height=15)
        
        column_widths = {'ID': 50, 'Customer': 120, 'Driver': 120, 'Pickup': 120, 
                        'Dropoff': 120, 'Date': 100, 'Time': 80, 'Status': 80}
        
        for col in columns:
            self.all_bookings_tree.heading(col, text=col)
            self.all_bookings_tree.column(col, width=column_widths.get(col, 100))
        
        self.all_bookings_tree.pack(expand=True, fill='both')
        
        self.load_all_bookings()
    
    def load_pending_bookings(self):
        for item in self.pending_tree.get_children():
            self.pending_tree.delete(item)
        
        bookings = self.db.get_pending_bookings()
        for booking in bookings:
            self.pending_tree.insert('', 'end', values=(
                booking['id'],
                booking['customer_name'],
                booking['pickup_location'],
                booking['dropoff_location'],
                booking['booking_date'],
                booking['booking_time']
            ))
    
    def load_available_drivers(self):
        drivers = self.db.get_available_drivers()
        driver_options = [f"{driver[0]} - {driver[1]}" for driver in drivers]
        self.driver_combo['values'] = driver_options
        if driver_options:
            self.driver_combo.set(driver_options[0])
    
    def load_all_bookings(self):
        for item in self.all_bookings_tree.get_children():
            self.all_bookings_tree.delete(item)
        
        bookings = self.db.get_pending_bookings()
        for booking in bookings:
            self.all_bookings_tree.insert('', 'end', values=(
                booking['id'],
                booking['customer_name'],
                'Not assigned',
                booking['pickup_location'],
                booking['dropoff_location'],
                booking['booking_date'],
                booking['booking_time'],
                booking['status'].upper()
            ))
    
    def assign_driver(self):
        selected_booking = self.pending_tree.selection()
        if not selected_booking:
            messagebox.showerror("Error", "❌ Please select a booking to assign!")
            return
        
        if not self.driver_var.get():
            messagebox.showerror("Error", "❌ Please select a driver!")
            return
        
        booking_id = self.pending_tree.item(selected_booking[0])['values'][0]
        driver_id = int(self.driver_var.get().split(' - ')[0])
        
        if self.db.assign_driver(booking_id, driver_id):
            messagebox.showinfo("Success", "✅ Driver assigned successfully!")
            self.load_pending_bookings()
            self.load_all_bookings()
            self.load_available_drivers()
        else:
            messagebox.showerror("Error", "❌ Failed to assign driver!")
    
    def clear_screen(self):
        for widget in self.root.winfo_children():
            widget.destroy()

class TaxiBookingSystem:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🚕 UltraTaxi - Premium Cab Service")
        self.root.geometry("1000x700")
        self.root.configure(bg='#1a1a1a')
        self.center_window()
        
        self.db = Database()
        self.auth = AuthSystem(self.db)
        
        self.current_user = None
        self.user_type = None
        
        self.show_login_screen()
        
    def center_window(self):
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
        
    def show_login_screen(self):
        self.clear_screen()
        
        main_container = tk.Frame(self.root, bg='#1a1a1a')
        main_container.pack(expand=True, fill='both', padx=50, pady=50)
        
        header_frame = tk.Frame(main_container, bg='#1a1a1a')
        header_frame.pack(pady=(0, 30))
        
        title_label = tk.Label(header_frame, 
                              text="🚕 ULTRA TAXI", 
                              font=('Arial', 32, 'bold'),
                              fg='#00ff88',
                              bg='#1a1a1a')
        title_label.pack()
        
        subtitle_label = tk.Label(header_frame,
                                 text="Premium Cab Service • Available 24/7",
                                 font=('Arial', 14),
                                 fg='#cccccc',
                                 bg='#1a1a1a')
        subtitle_label.pack(pady=(5, 0))
        
        login_card = tk.Frame(main_container, bg='#2d2d2d', relief='raised', bd=1)
        login_card.pack(expand=True, fill='both', padx=100, pady=20)
        
        login_content = tk.Frame(login_card, bg='#2d2d2d')
        login_content.pack(expand=True, fill='both', padx=40, pady=40)
        
        type_frame = tk.Frame(login_content, bg='#2d2d2d')
        type_frame.pack(pady=(0, 30))
        
        tk.Label(type_frame, text="Login As:", 
                font=('Arial', 16, 'bold'),
                fg='#ffffff',
                bg='#2d2d2d').pack()
        
        self.user_type_var = tk.StringVar(value="customer")
        user_types = [("👤 Customer", "customer"), 
                     ("🚗 Driver", "driver"), 
                     ("⚡ Admin", "admin")]
        
        for text, value in user_types:
            tk.Radiobutton(type_frame, text=text, variable=self.user_type_var,
                          value=value, font=('Arial', 12),
                          fg='#ffffff', bg='#2d2d2d',
                          selectcolor='#00ff88').pack(pady=5)
        
        form_frame = tk.Frame(login_content, bg='#2d2d2d')
        form_frame.pack(pady=20)
        
        tk.Label(form_frame, text="Email:", 
                font=('Arial', 12, 'bold'),
                fg='#ffffff',
                bg='#2d2d2d').grid(row=0, column=0, sticky='w', pady=10)
        
        self.email_entry = tk.Entry(form_frame, font=('Arial', 12),
                                   width=30, bg='#3d3d3d', fg='#ffffff',
                                   insertbackground='white')
        self.email_entry.grid(row=0, column=1, padx=10, pady=10)
        
        tk.Label(form_frame, text="Password:", 
                font=('Arial', 12, 'bold'),
                fg='#ffffff',
                bg='#2d2d2d').grid(row=1, column=0, sticky='w', pady=10)
        
        self.password_entry = tk.Entry(form_frame, font=('Arial', 12),
                                      width=30, show='*',
                                      bg='#3d3d3d', fg='#ffffff',
                                      insertbackground='white')
        self.password_entry.grid(row=1, column=1, padx=10, pady=10)
        
        button_frame = tk.Frame(login_content, bg='#2d2d2d')
        button_frame.pack(pady=30)
        
        login_btn = tk.Button(button_frame, text="🚀 Login",
                             font=('Arial', 12, 'bold'),
                             bg='#00ff88', fg='#1a1a1a',
                             padx=30, pady=10,
                             command=self.login)
        login_btn.pack(side='left', padx=10)
        
        register_btn = tk.Button(button_frame, text="📝 Register",
                               font=('Arial', 12, 'bold'),
                               bg='#ff6b6b', fg='#1a1a1a',
                               padx=30, pady=10,
                               command=self.show_registration)
        register_btn.pack(side='left', padx=10)
        
        demo_frame = tk.Frame(login_content, bg='#2d2d2d')
        demo_frame.pack(pady=20)
        
        demo_text = """💡 Demo Accounts:
        Customer: customer@test.com / password123
        Driver: driver@test.com / password123  
        Admin: admin@taxi.com / admin123"""
        
        demo_label = tk.Label(demo_frame, text=demo_text,
                            font=('Arial', 10),
                            fg='#888888', bg='#2d2d2d',
                            justify='left')
        demo_label.pack()
        
    def show_registration(self):
        registration_window = tk.Toplevel(self.root)
        registration_window.title("🚕 Register - UltraTaxi")
        registration_window.geometry("500x600")
        registration_window.configure(bg='#1a1a1a')
        registration_window.resizable(False, False)
        registration_window.transient(self.root)
        registration_window.grab_set()
        
        registration_window.update_idletasks()
        x = (registration_window.winfo_screenwidth() // 2) - (500 // 2)
        y = (registration_window.winfo_screenheight() // 2) - (600 //3)