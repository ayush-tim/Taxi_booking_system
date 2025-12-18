import tkinter as tk
from tkinter import ttk

class DriverDashboard:
    def __init__(self, root, db, user, logout_callback):
        self.root = root
        self.db = db
        self.user = user
        self.logout_callback = logout_callback
        
        self.setup_ui()
    
    def setup_ui(self):
        self.clear_screen()
        
        # Main container
        main_container = tk.Frame(self.root, bg='#1a1a1a')
        main_container.pack(expand=True, fill='both', padx=20, pady=20)
        
        # Header
        header_frame = tk.Frame(main_container, bg='#1a1a1a')
        header_frame.pack(fill='x', pady=(0, 20))
        
        # Welcome message
        welcome_label = tk.Label(header_frame, 
                               text=f"🚗 Welcome, Driver {self.user['name']}!",
                               font=('Arial', 20, 'bold'),
                               fg='#00ff88',
                               bg='#1a1a1a')
        welcome_label.pack(side='left')
        
        # Logout button
        logout_btn = tk.Button(header_frame, text="🚪 Logout",
                              font=('Arial', 10, 'bold'),
                              bg='#ff6b6b', fg='#1a1a1a',
                              padx=15, pady=5,
                              command=self.logout_callback)
        logout_btn.pack(side='right')
        
        # Trips card
        card = tk.Frame(main_container, bg='#2d2d2d', relief='raised', bd=1)
        card.pack(expand=True, fill='both', padx=50, pady=30)
        
        content_frame = tk.Frame(card, bg='#2d2d2d')
        content_frame.pack(expand=True, fill='both', padx=20, pady=20)
        
        tk.Label(content_frame, text="📋 Your Assigned Trips",
                font=('Arial', 18, 'bold'),
                fg='#00ff88',
                bg='#2d2d2d').pack(pady=(0, 20))
        
        # Create treeview for trips
        columns = ('ID', 'Customer', 'Pickup', 'Dropoff', 'Date', 'Time', 'Status')
        self.trips_tree = ttk.Treeview(content_frame, columns=columns, show='headings', height=15)
        
        # Define headings
        for col in columns:
            self.trips_tree.heading(col, text=col)
            self.trips_tree.column(col, width=120)
        
        self.trips_tree.pack(expand=True, fill='both')
        
        self.load_trips()
    
    def load_trips(self):
        # Clear existing items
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