import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import hashlib
from datetime import datetime
from PIL import Image, ImageTk  # requires: pip install pillow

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
            booking_date = booking_data.get('booking_date') or datetime.now().strftime('%Y-%m-%d')
            booking_time = booking_data.get('booking_time') or datetime.now().strftime('%H:%M')
            driver_id = booking_data.get('driver_id')
            status = 'assigned' if driver_id else 'pending'
            
            cursor.execute('''
                INSERT INTO bookings (customer_id, driver_id, pickup_location, dropoff_location, booking_date, booking_time, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (booking_data['customer_id'], driver_id,
                  booking_data['pickup_location'],
                  booking_data['dropoff_location'], booking_date,
                  booking_time, status))
            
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

    def get_users_by_type(self, user_type):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, name, email, phone, address, created_at
            FROM users
            WHERE user_type = ?
            ORDER BY created_at DESC
        ''', (user_type,))

        users = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return users
    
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
        
        # Only return assigned bookings (not completed or cancelled)
        cursor.execute('''
            SELECT b.*, u.name as customer_name 
            FROM bookings b 
            JOIN users u ON b.customer_id = u.id 
            WHERE b.driver_id = ? AND b.status = 'assigned'
            ORDER BY b.booking_date DESC, b.booking_time DESC
        ''', (driver_id,))
        
        bookings = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return bookings

    def update_booking_status(self, booking_id, status, driver_id=None):
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            if driver_id is not None:
                cursor.execute('''
                    UPDATE bookings
                    SET status = ?
                    WHERE id = ? AND driver_id = ?
                ''', (status, booking_id, driver_id))
            else:
                cursor.execute('''
                    UPDATE bookings
                    SET status = ?
                    WHERE id = ?
                ''', (status, booking_id))

            conn.commit()
            success = cursor.rowcount > 0
            conn.close()
            return success
        except Exception as e:
            print(f"Error updating booking status: {e}")
            return False
    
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
        
        labels = ["📍 Pickup Location:", "🎯 Dropoff Location:"]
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
        book_btn.grid(row=2, column=0, columnspan=2, pady=30)
    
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
        columns = ('ID', 'Pickup', 'Dropoff', 'Date', 'Time', 'Status', 'Driver')
        
        # Add scrollbar
        tree_frame = tk.Frame(content_frame, bg='#2d2d2d')
        tree_frame.pack(expand=True, fill='both')
        
        y_scroll = ttk.Scrollbar(tree_frame, orient='vertical')
        self.bookings_tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=12,
                                          yscrollcommand=y_scroll.set, style="Treeview")
        
        y_scroll.config(command=self.bookings_tree.yview)
        y_scroll.pack(side='right', fill='y')
        self.bookings_tree.pack(side='left', expand=True, fill='both')
        
        for col in columns:
            self.bookings_tree.heading(col, text=col)
            self.bookings_tree.column(col, width=120, anchor='center')
        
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
        
        if not all([pickup, dropoff]):
            messagebox.showerror("Error", "❌ Please fill all fields!")
            return
        
        # Create booking without driver - admin will assign later
        booking_data = {
            'customer_id': self.user['id'],
            'pickup_location': pickup,
            'dropoff_location': dropoff,
            'driver_id': None  # No driver assigned yet
        }
        
        booking_id = self.db.create_booking(booking_data)
        if booking_id:
            messagebox.showinfo("Success", "🎉 Booking request submitted! Admin will assign a driver soon.")
            for entry in self.entries.values():
                entry.delete(0, tk.END)
            self.load_bookings()
        else:
            messagebox.showerror("Error", "❌ Failed to create booking!")
    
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
            if getattr(self.root, 'background_label', None) and widget == self.root.background_label:
                continue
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

        welcome_label = tk.Label(
            header_frame,
            text=f"🚗 Welcome, Driver {self.user['name']}!",
            font=('Arial', 20, 'bold'),
            fg='#00ff88',
            bg='#1a1a1a'
        )
        welcome_label.pack(side='left')

        logout_btn = tk.Button(
            header_frame,
            text="🚪 Logout",
            font=('Arial', 10, 'bold'),
            bg='#ff6b6b',
            fg='#1a1a1a',
            padx=15,
            pady=5,
            command=self.logout_callback
        )
        logout_btn.pack(side='right')

        content_frame = tk.Frame(main_container, bg='#1a1a1a')
        content_frame.pack(expand=True, fill='both')

        tk.Label(
            content_frame,
            text="📋 Your Assigned Rides",
            font=('Arial', 16, 'bold'),
            fg='#00ff88',
        ).pack(pady=(0, 10))

        columns = ('ID', 'Customer', 'Pickup', 'Dropoff', 'Date', 'Time', 'Status')
        
        # Add scrollbar
        tree_frame = tk.Frame(content_frame, bg='#1a1a1a')
        tree_frame.pack(expand=True, fill='both', padx=10, pady=10)
        
        y_scroll = ttk.Scrollbar(tree_frame, orient='vertical')
        self.tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=15, 
                                 yscrollcommand=y_scroll.set, style="Treeview")
        
        y_scroll.config(command=self.tree.yview)
        y_scroll.pack(side='right', fill='y')
        self.tree.pack(side='left', expand=True, fill='both')

        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=110, anchor='center')

        btn_frame = tk.Frame(content_frame, bg='#1a1a1a')
        btn_frame.pack(pady=10)

        accept_btn = tk.Button(
            btn_frame,
            text="✅ Mark as Completed",
            font=('Arial', 11, 'bold'),
            bg='#00ff88',
            fg='#1a1a1a',
            padx=20,
            pady=6,
            command=self.mark_completed
        )
        accept_btn.pack(side='left', padx=5)

        refresh_btn = tk.Button(
            btn_frame,
            text="🔄 Refresh",
            font=('Arial', 11, 'bold'),
            bg='#3d3d3d',
            fg='#ffffff',
            padx=20,
            pady=6,
            command=self.load_bookings
        )
        refresh_btn.pack(side='left', padx=5)

        self.load_bookings()

    def load_bookings(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        try:
            bookings = self.db.get_driver_bookings(int(self.user['id']))
            
            if not bookings:
                pass
                
            for booking in bookings:
                self.tree.insert(
                    '',
                    'end',
                    values=(
                        booking['id'],
                        booking['customer_name'],
                        booking['pickup_location'],
                        booking['dropoff_location'],
                        booking['booking_date'],
                        booking['booking_time'],
                        booking['status'].upper()
                    )
                )
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load bookings: {e}")

    def mark_completed(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "❌ Please select a booking to update!")
            return

        booking_id = self.tree.item(selected[0])['values'][0]
        if messagebox.askyesno("Confirm", "Mark this ride as completed?"):
            if self.db.update_booking_status(booking_id, 'completed', driver_id=self.user['id']):
                messagebox.showinfo("Success", "✅ Ride marked as completed!")
                self.load_bookings()
            else:
                messagebox.showerror("Error", "❌ Failed to update ride status!")

    def clear_screen(self):
        for widget in self.root.winfo_children():
            if getattr(self.root, 'background_label', None) and widget == self.root.background_label:
                continue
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

        welcome_label = tk.Label(
            header_frame,
            text=f"⚡ Admin Panel - {self.user['name']}",
            font=('Arial', 20, 'bold'),
            fg='#00ff88',
            bg='#1a1a1a'
        )
        welcome_label.pack(side='left')

        logout_btn = tk.Button(
            header_frame,
            text="🚪 Logout",
            font=('Arial', 10, 'bold'),
            bg='#ff6b6b',
            fg='#1a1a1a',
            padx=15,
            pady=5,
            command=self.logout_callback
        )
        logout_btn.pack(side='right')

        content_frame = tk.Frame(main_container, bg='#1a1a1a')
        content_frame.pack(expand=True, fill='both')

        tk.Label(
            content_frame,
            text="📋 Pending Bookings - Assign Drivers",
            font=('Arial', 16, 'bold'),
            fg='#00ff88',
            bg='#1a1a1a'
        ).pack(pady=(0, 10))

        columns = ('ID', 'Customer', 'Pickup', 'Dropoff', 'Date', 'Time', 'Status')
        columns = ('ID', 'Customer', 'Pickup', 'Dropoff', 'Date', 'Time', 'Status')
        
        # Add scrollbar
        tree_frame = tk.Frame(content_frame, bg='#1a1a1a')
        tree_frame.pack(expand=True, fill='both', padx=10, pady=10)
        
        y_scroll = ttk.Scrollbar(tree_frame, orient='vertical')
        self.tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=12,
                                 yscrollcommand=y_scroll.set, style="Treeview")
        
        y_scroll.config(command=self.tree.yview)
        y_scroll.pack(side='right', fill='y')
        self.tree.pack(side='left', expand=True, fill='both')
        
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=110, anchor='center')

        # Driver assignment frame
        assign_frame = tk.Frame(content_frame, bg='#1a1a1a')
        assign_frame.pack(fill='x', pady=10)

        tk.Label(
            assign_frame,
            text="Select Driver:",
            font=('Arial', 11, 'bold'),
            fg='#ffffff',
            bg='#1a1a1a'
        ).pack(side='left', padx=(0, 10))

        self.driver_var = tk.StringVar()
        self.driver_combo = ttk.Combobox(
            assign_frame,
            textvariable=self.driver_var,
            state='readonly',
            width=25
        )
        self.driver_combo.pack(side='left', padx=(0, 20))
        self.load_available_drivers()

        assign_btn = tk.Button(
            assign_frame,
            text="🚗 Assign Driver",
            font=('Arial', 11, 'bold'),
            bg='#00ff88',
            fg='#1a1a1a',
            padx=20,
            pady=6,
            command=self.assign_driver
        )
        assign_btn.pack(side='left', padx=5)

        btn_frame = tk.Frame(content_frame, bg='#1a1a1a')
        btn_frame.pack(pady=10)

        cancel_btn = tk.Button(
            btn_frame,
            text="❌ Cancel Booking",
            font=('Arial', 11, 'bold'),
            bg='#ff6b6b',
            fg='#1a1a1a',
            padx=20,
            pady=6,
            command=self.cancel_booking
        )
        cancel_btn.pack(side='left', padx=5)

        refresh_btn = tk.Button(
            btn_frame,
            text="🔄 Refresh",
            font=('Arial', 11, 'bold'),
            bg='#3d3d3d',
            fg='#ffffff',
            padx=20,
            pady=6,
            command=self.load_bookings
        )
        refresh_btn.pack(side='left', padx=5)

        self.load_bookings()

    def load_bookings(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        bookings = self.db.get_pending_bookings()
        for booking in bookings:
            self.tree.insert(
                '',
                'end',
                values=(
                    booking['id'],
                    booking['customer_name'],
                    booking['pickup_location'],
                    booking['dropoff_location'],
                    booking['booking_date'],
                    booking['booking_time'],
                    booking['status'].upper()
                )
            )

    def load_available_drivers(self):
        drivers = self.db.get_available_drivers()
        driver_options = [f"{driver[0]} - {driver[1]}" for driver in drivers]
        self.driver_combo['values'] = driver_options
        if driver_options:
            self.driver_combo.set(driver_options[0])
        else:
            self.driver_combo.set('')

    def assign_driver(self):
        selected_booking = self.tree.selection()
        if not selected_booking:
            messagebox.showerror("Error", "❌ Please select a booking to assign!")
            return

        if not self.driver_var.get():
            messagebox.showerror("Error", "❌ Please select a driver!")
            return

        booking_id = self.tree.item(selected_booking[0])['values'][0]
        driver_id = int(self.driver_var.get().split(' - ')[0])

        if self.db.assign_driver(booking_id, driver_id):
            messagebox.showinfo("Success", "✅ Driver assigned successfully!")
            self.load_bookings()
            self.load_available_drivers()
        else:
            messagebox.showerror("Error", "❌ Failed to assign driver!")

    def cancel_booking(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "❌ Please select a booking to cancel!")
            return

        booking_id = self.tree.item(selected[0])['values'][0]
        if messagebox.askyesno("Confirm", "Cancel this booking?"):
            if self.db.cancel_booking(booking_id):
                messagebox.showinfo("Success", "✅ Booking cancelled!")
                self.load_bookings()
            else:
                messagebox.showerror("Error", "❌ Failed to cancel booking!")

    def clear_screen(self):
        for widget in self.root.winfo_children():
            if getattr(self.root, 'background_label', None) and widget == self.root.background_label:
                continue
            widget.destroy()


class TaxiBookingSystem:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🚕 UltraTaxi - Booking System")
        self.root.geometry("1200x750")
        self.root.configure(bg='#cdd1da')
        self.root.resizable(True, True)
        self.root.minsize(1050, 650)
        self.is_fullscreen = False
        self._setup_window_controls()

        # Load background image (file must be in same folder, e.g. 'background.png')
        self.bg_original = None
        self.bg_photo = None
        self.background_label = None
        self.last_bg_size = (0, 0)
        try:
            self.bg_original = Image.open("background.png")  # change name if your file is different
        except Exception as e:
            print("Background image not loaded:", e)

        self.root.background_canvas = None
        self.login_mode = False
        self.login_widgets = {}
        
        if self.bg_original:
            self.background_canvas = tk.Canvas(self.root, highlightthickness=0)
            self.background_canvas.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.background_canvas.tk.call('lower', self.background_canvas._w)
            self.root.background_canvas = self.background_canvas
            self.root.bind("<Configure>", self._on_root_resize)
            self.root.update_idletasks()
            self._update_background(self.root.winfo_width(), self.root.winfo_height())

        self.db = Database()
        self.auth = AuthSystem(self.db)
        self.current_user = None
        self.user_type = None

        self.show_login_screen()

    def _update_background(self, width, height):
        if not self.bg_original or width <= 0 or height <= 0:
            return
        if (width, height) == self.last_bg_size and not self.login_mode:
            return
            
        # Create base image
        resized = self.bg_original.resize((width, height), Image.LANCZOS)
        
        # No overlay - fully transparent, background image shows through completely
            
        self.bg_photo = ImageTk.PhotoImage(resized)
        
        if self.background_canvas:
            self.background_canvas.delete("bg_img")
            self.background_canvas.create_image(0, 0, image=self.bg_photo, anchor='nw', tags="bg_img")
            self.background_canvas.lower("bg_img")
            
        if self.login_mode:
            self._draw_login_interface(width, height)
            
        self.last_bg_size = (width, height)

    def _refresh_hero_image(self, width, height):
        """Resize and place the hero image for the modern login layout."""
        if not getattr(self, 'hero_label', None) or not self.bg_original:
            return
        if width <= 0 or height <= 0:
            return

        hero = self.bg_original.resize((max(50, width), max(50, height)), Image.LANCZOS)
        self.hero_photo = ImageTk.PhotoImage(hero)
        self.hero_label.configure(image=self.hero_photo)
        self.hero_label.image = self.hero_photo

    def _draw_login_interface(self, width, height):
        if not self.background_canvas:
            return
            
        self.background_canvas.delete("login_ui")
        
        cx = width // 2
        cy = height // 2
        
        # Header with shadow effect for visibility
        self.background_canvas.create_text(cx + 2, cy - 180 + 2, text="🚕 Welcome to UltraTaxi", font=('Arial', 22, 'bold'), fill='#ffffff', tags="login_ui")
        self.background_canvas.create_text(cx, cy - 180, text="🚕 Welcome to UltraTaxi", font=('Arial', 22, 'bold'), fill='#0066cc', tags="login_ui")
        
        # Login As with shadow
        self.background_canvas.create_text(cx + 1, cy - 130 + 1, text="Login As:", font=('Arial', 16, 'bold'), fill='#ffffff', tags="login_ui")
        self.background_canvas.create_text(cx, cy - 130, text="Login As:", font=('Arial', 16, 'bold'), fill='#000000', tags="login_ui")
        
        # Radiobuttons
        start_y = cy - 100
        for i, rb in enumerate(self.login_widgets.get('radios', [])):
            self.background_canvas.create_window(cx, start_y + (i * 30), window=rb, tags="login_ui")
            
        # Form labels with shadow
        self.background_canvas.create_text(cx - 100 + 1, cy + 20 + 1, text="Email:", font=('Arial', 12, 'bold'), fill='#ffffff', anchor='e', tags="login_ui")
        self.background_canvas.create_text(cx - 100, cy + 20, text="Email:", font=('Arial', 12, 'bold'), fill='#000000', anchor='e', tags="login_ui")
        self.background_canvas.create_window(cx + 50, cy + 20, window=self.email_entry, width=250, tags="login_ui")
        
        self.background_canvas.create_text(cx - 100 + 1, cy + 70 + 1, text="Password:", font=('Arial', 12, 'bold'), fill='#ffffff', anchor='e', tags="login_ui")
        self.background_canvas.create_text(cx - 100, cy + 70, text="Password:", font=('Arial', 12, 'bold'), fill='#000000', anchor='e', tags="login_ui")
        self.background_canvas.create_window(cx + 50, cy + 70, window=self.password_entry, width=250, tags="login_ui")
        
        # Buttons
        self.background_canvas.create_window(cx - 80, cy + 140, window=self.login_btn, tags="login_ui")
        self.background_canvas.create_window(cx + 80, cy + 140, window=self.register_btn, tags="login_ui")

    def _on_root_resize(self, event):
        if event.widget is self.root:
            self._update_background(event.width, event.height)

    def _setup_window_controls(self):
        # Allow toggling fullscreen via keyboard or menu
        self.root.bind("<F11>", self.toggle_fullscreen)
        self.root.bind("<Escape>", self.exit_fullscreen)

        menubar = tk.Menu(self.root)
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="Toggle Fullscreen (F11)", command=self.toggle_fullscreen)
        view_menu.add_command(label="Exit Fullscreen (Esc)", command=self.exit_fullscreen)
        menubar.add_cascade(label="View", menu=view_menu)
        self.root.config(menu=menubar)

        try:
            self.root.state('zoomed')
        except tk.TclError:
            pass

    def toggle_fullscreen(self, event=None):
        self.is_fullscreen = not self.is_fullscreen
        self.root.attributes('-fullscreen', self.is_fullscreen)
        if not self.is_fullscreen:
            try:
                self.root.state('zoomed')
            except tk.TclError:
                pass

    def exit_fullscreen(self, event=None):
        if self.is_fullscreen:
            self.is_fullscreen = False
            self.root.attributes('-fullscreen', False)
            try:
                self.root.state('zoomed')
            except tk.TclError:
                pass

    def show_login_screen(self):
        self.clear_screen()
        self.login_mode = False  # we now build a custom layout instead of drawing on the canvas

        self.root.configure(bg='#cdd1da')
        self.root.update_idletasks()

        # Modern UI styling
        # Modern UI styling
        style = ttk.Style()
        try:
            style.theme_use('clam')
        except:
            pass
            
        style.configure(
            "Login.TRadiobutton",
            background='#f9f7f2',
            foreground='#3a3a3a',
            font=('Arial', 11, 'bold'),
            padding=6
        )
        style.map(
            "Login.TRadiobutton",
            background=[('selected', '#ffe07d')],
            foreground=[('selected', '#1a1a1a')]
        )
        
        # Global Treeview Style for all dashboards
        style.configure("Treeview", 
                        background="#2d2d2d",
                        foreground="white",
                        fieldbackground="#2d2d2d",
                        font=('Arial', 10))
        style.configure("Treeview.Heading",
                        background="#3d3d3d",
                        foreground="white",
                        font=('Arial', 11, 'bold'))
        style.map("Treeview", background=[('selected', '#00ff88')], foreground=[('selected', '#1a1a1a')])

        shell = tk.Frame(self.root, bg='#cdd1da')
        shell.pack(expand=True, fill='both', padx=20, pady=20)

        card = tk.Frame(shell, bg='#f7f7f8', bd=0, highlightthickness=0)
        card.place(relx=0.5, rely=0.5, anchor='center', relwidth=0.9, relheight=0.85)

        left = tk.Frame(card, bg='#f9f7f2')
        left.place(relx=0, rely=0, relwidth=0.44, relheight=1)

        right = tk.Frame(card, bg='#ffffff')
        right.place(relx=0.44, rely=0, relwidth=0.56, relheight=1)

        # Hero area with background image
        self.hero_label = tk.Label(right, bg='#ffffff', bd=0)
        self.hero_label.place(relwidth=1, relheight=1)
        right.bind(
            "<Configure>",
            lambda e: self._refresh_hero_image(e.width, e.height)
        )
        self._refresh_hero_image(
            max(300, int(right.winfo_width() or self.root.winfo_width() * 0.55)),
            max(300, int(right.winfo_height() or self.root.winfo_height() * 0.75))
        )

        tag = tk.Label(
            right,
            text="Task Review with Team",
            font=('Arial', 10, 'bold'),
            bg='#ffd44d',
            fg='#1a1a1a',
            padx=12,
            pady=6
        )
        tag.place(relx=0.08, rely=0.08)

        # Left form content
        brand = tk.Label(
            left,
            text="Crextio",
            font=('Arial', 12, 'bold'),
            bg='#e9e7de',
            fg='#4a4a4a',
            padx=16,
            pady=8
        )
        brand.place(relx=0.07, rely=0.05)

        form = tk.Frame(left, bg='#f9f7f2')
        form.pack(expand=True, fill='both', padx=35, pady=40)

        tk.Label(
            form,
            text="Create an account",
            font=('Arial', 22, 'bold'),
            bg='#f9f7f2',
            fg='#303030'
        ).pack(anchor='w', pady=(10, 20))

        tk.Label(
            form,
            text="Login as",
            font=('Arial', 11, 'bold'),
            bg='#f9f7f2',
            fg='#3a3a3a'
        ).pack(anchor='w')

        self.user_type_var = tk.StringVar(value="customer")
        type_frame = tk.Frame(form, bg='#f9f7f2')
        type_frame.pack(anchor='w', pady=(6, 20))
        for text, value in [("Customer", "customer"), ("Driver", "driver"), ("Admin", "admin")]:
            ttk.Radiobutton(
                type_frame,
                text=text,
                value=value,
                variable=self.user_type_var,
                style="Login.TRadiobutton"
            ).pack(side='left', padx=4)

        def build_input(label_text, show=None):
            tk.Label(
                form,
                text=label_text,
                font=('Arial', 11, 'bold'),
                bg='#f9f7f2',
                fg='#4a4a4a'
            ).pack(anchor='w')

            wrapper = tk.Frame(
                form,
                bg='white',
                bd=0,
                highlightthickness=1,
                highlightbackground='#e1e1e1',
                highlightcolor='#ffc94d'
            )
            wrapper.pack(fill='x', pady=(6, 16))

            entry = tk.Entry(
                wrapper,
                font=('Arial', 12),
                relief='flat',
                bg='white',
                fg='#1f1f1f',
                insertbackground='#1f1f1f',
                show=show
            )
            entry.pack(fill='x', padx=12, pady=12)
            return entry

        self.email_entry = build_input("Email")
        self.password_entry = build_input("Password", show='*')

        self.login_btn = tk.Button(
            form,
            text="Submit",
            font=('Arial', 13, 'bold'),
            bg='#ffd44d',
            fg='#2a2a2a',
            activebackground='#ffcc3d',
            activeforeground='#2a2a2a',
            bd=0,
            relief='flat',
            padx=16,
            pady=12,
            command=self.login
        )
        self.login_btn.pack(fill='x', pady=(0, 12))

        self.register_btn = tk.Button(
            form,
            text="Create account",
            font=('Arial', 12, 'bold'),
            bg='#ffffff',
            fg='#2a2a2a',
            activebackground='#f0f0f0',
            bd=1,
            relief='solid',
            highlightthickness=0,
            command=self.show_registration
        )
        self.register_btn.pack(fill='x', pady=(0, 16))

        footer = tk.Frame(left, bg='#f9f7f2')
        footer.pack(fill='x', padx=35, pady=(10, 20))
        tk.Label(
            footer,
            text="Have any account?",
            font=('Arial', 10),
            bg='#f9f7f2',
            fg='#4a4a4a'
        ).pack(side='left')
        tk.Button(
            footer,
            text="Sign in",
            font=('Arial', 10, 'underline'),
            bg='#f9f7f2',
            fg='#1a1a1a',
            bd=0,
            relief='flat',
            activebackground='#f9f7f2'
        ).pack(side='left', padx=(6, 0))
        tk.Button(
            footer,
            text="Terms & Conditions",
            font=('Arial', 10, 'underline'),
            bg='#f9f7f2',
            fg='#4a4a4a',
            bd=0,
            relief='flat',
            activebackground='#f9f7f2',
            command=lambda: messagebox.showinfo("Terms & Conditions", "Add your terms and conditions content here.")
        ).pack(side='right')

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
        y = (registration_window.winfo_screenheight() // 2) - (600 // 2)
        registration_window.geometry(f"500x600+{x}+{y}")

        form_frame = tk.Frame(registration_window, bg='#1a1a1a')
        form_frame.pack(expand=True, fill='both', padx=30, pady=30)

        tk.Label(
            form_frame,
            text="Create an Account",
            font=('Arial', 20, 'bold'),
            fg='#00ff88',
            bg='#1a1a1a'
        ).pack(pady=(0, 20))

        fields = [
            ("Full Name", 'name'),
            ("Email", 'email'),
            ("Phone", 'phone'),
            ("Address", 'address'),
            ("Password", 'password')
        ]

        entry_vars = {}
        for label_text, key in fields:
            label = tk.Label(
                form_frame,
                text=label_text,
                font=('Arial', 11, 'bold'),
                fg='#ffffff',
                bg='#1a1a1a'
            )
            label.pack(anchor='w', pady=(10, 0))

            show = '*' if key == 'password' else None
            entry = tk.Entry(
                form_frame,
                font=('Arial', 12),
                width=35,
                show=show,
                bg='#2d2d2d',
                fg='#ffffff',
                insertbackground='white'
            )
            entry.pack(pady=5)
            entry_vars[key] = entry

        tk.Label(
            form_frame,
            text="Register As",
            font=('Arial', 11, 'bold'),
            fg='#ffffff',
            bg='#1a1a1a'
        ).pack(anchor='w', pady=(15, 0))

        reg_user_type = tk.StringVar(value='customer')
        type_frame = tk.Frame(form_frame, bg='#1a1a1a')
        type_frame.pack(anchor='w', pady=5)
        for text, value in [("Customer", "customer"), ("Driver", "driver"), ("Admin", "admin")]:
            tk.Radiobutton(
                type_frame,
                text=text,
                variable=reg_user_type,
                value=value,
                font=('Arial', 11),
                fg='#ffffff',
                bg='#1a1a1a',
                selectcolor='#00ff88'
            ).pack(side='left', padx=10)

        def submit_registration():
            data = {key: entry.get().strip() for key, entry in entry_vars.items()}
            data['user_type'] = reg_user_type.get()

            success, message = self.auth.register(data)
            if success:
                messagebox.showinfo("Success", message)
                registration_window.destroy()
            else:
                messagebox.showerror("Error", message)

        action_btn = tk.Button(
            form_frame,
            text="Create Account",
            font=('Arial', 12, 'bold'),
            bg='#00ff88',
            fg='#1a1a1a',
            padx=20,
            pady=10,
            command=submit_registration
        )
        action_btn.pack(pady=30)

    def login(self):
        email = self.email_entry.get().strip()
        password = self.password_entry.get().strip()
        user_type = self.user_type_var.get()

        if not email or not password:
            messagebox.showerror("Error", "Please enter both email and password.")
            return

        success, result = self.auth.login(email, password, user_type)
        if not success:
            messagebox.showerror("Login Failed", result)
            return

        self.current_user = result
        self.user_type = user_type

        if user_type == 'customer':
            CustomerDashboard(self.root, self.db, self.current_user, self.logout)
        elif user_type == 'driver':
            DriverDashboard(self.root, self.db, self.current_user, self.logout)
        else:
            AdminDashboard(self.root, self.db, self.current_user, self.logout)

    def logout(self):
        self.current_user = None
        self.user_type = None
        self.show_login_screen()

    def clear_screen(self):
        self.login_mode = False
        for widget in self.root.winfo_children():
            if getattr(self.root, 'background_canvas', None) and widget == self.root.background_canvas:
                continue
            widget.destroy()


if __name__ == "__main__":
    app = TaxiBookingSystem()
    app.root.mainloop()
