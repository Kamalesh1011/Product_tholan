import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import sqlite3
import pathlib
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
import hashlib
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from tkcalendar import DateEntry
import pandas as pd

# Database path
DB_PATH = pathlib.Path('mobile_shop.db')


class MobileShopApp:
    def __init__(self, root):
        self.root = root
        self.root.title("MOBILE SHOP MANAGEMENT SYSTEM")
        self.root.geometry("1400x800")
        self.root.minsize(1200, 700)
        
        self.current_user = None
        self.current_role = None
        
        # Color scheme
        self.colors = {
            'primary': '#1a237e',      # Deep Blue
            'secondary': '#283593',    # Indigo
            'accent': '#00c853',       # Green
            'admin': '#d32f2f',        # Red
            'bg': '#f5f5f5',          # Light Gray
            'card_bg': '#ffffff',      # White
            'warning': '#ff9800',      # Orange
            'success': '#4caf50',      # Light Green
            'info': '#2196f3',        # Blue
            'dark_text': '#212121',
            'sidebar': '#37474f'       # Blue Gray
        }
        
        # Font scheme
        self.fonts = {
            'title': ('Arial', 28, 'bold'),
            'subtitle': ('Arial', 16, 'bold'),
            'heading': ('Arial', 14, 'bold'),
            'normal': ('Arial', 11),
            'bold': ('Arial', 11, 'bold'),
            'large': ('Arial', 32, 'bold')
        }
        
        # Apply styling
        self.style = ttk.Style()
        self.style.theme_use('clam')
        self.style.configure('TNotebook', background=self.colors['bg'], borderwidth=0)
        self.style.configure('TNotebook.Tab', background=self.colors['secondary'], 
                           foreground='white', padding=[15, 8], font=self.fonts['normal'])
        self.style.map('TNotebook.Tab', background=[('selected', self.colors['primary'])])
        self.style.configure('TButton', background=self.colors['primary'], 
                           foreground='white', font=self.fonts['bold'])
        self.style.configure('Treeview.Heading', font=self.fonts['bold'])
        self.style.configure('Treeview', font=self.fonts['normal'], rowheight=25)
        
        # Initialize database and show login
        self.init_db()
        self.show_login()
        
    def init_db(self):
        """Initialize database with all required tables."""
        con = sqlite3.connect(DB_PATH)
        con.executescript("""
            PRAGMA foreign_keys = ON;
            
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin', 'manager', 'user')),
                full_name TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now')),
                is_active INTEGER DEFAULT 1
            );
            
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                emp_id TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                email TEXT,
                position TEXT,
                salary REAL DEFAULT 0,
                salary_date INTEGER DEFAULT 1,
                joined_date TEXT DEFAULT (date('now')),
                is_active INTEGER DEFAULT 1
            );
            
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                emp_id TEXT NOT NULL REFERENCES employees(emp_id),
                date TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('Present', 'Absent', 'Half-Day', 'Leave')),
                check_in_time TEXT,
                check_out_time TEXT,
                notes TEXT,
                marked_by TEXT,
                marked_at TEXT DEFAULT (datetime('now')),
                UNIQUE(emp_id, date)
            );
            
            CREATE TABLE IF NOT EXISTS salary_payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                emp_id TEXT NOT NULL REFERENCES employees(emp_id),
                month TEXT NOT NULL,
                year INTEGER NOT NULL,
                amount_paid REAL NOT NULL,
                payment_date TEXT NOT NULL,
                notes TEXT,
                paid_by TEXT,
                created_at TEXT DEFAULT (datetime('now')),
                UNIQUE(emp_id, month, year)
            );
            
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                category TEXT,
                stock_quantity INTEGER DEFAULT 0,
                threshold_quantity INTEGER DEFAULT 5,
                price REAL NOT NULL,
                cost_price REAL,
                brand TEXT,
                model TEXT,
                description TEXT,
                added_date TEXT DEFAULT (date('now')),
                is_active INTEGER DEFAULT 1
            );
            
            CREATE TABLE IF NOT EXISTS stock_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT NOT NULL REFERENCES products(product_id),
                transaction_type TEXT NOT NULL CHECK(transaction_type IN ('IN', 'OUT', 'ADJUSTMENT')),
                quantity INTEGER NOT NULL,
                transaction_date TEXT DEFAULT (date('now')),
                notes TEXT,
                created_by TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            );
            
            CREATE TABLE IF NOT EXISTS cash_register (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                denomination INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                total REAL NOT NULL,
                created_by TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            );
            
            CREATE TABLE IF NOT EXISTS cash_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL DEFAULT (date('now')),
                type TEXT NOT NULL CHECK(type IN ('OPENING', 'CLOSING', 'DEPOSIT', 'WITHDRAWAL')),
                amount REAL NOT NULL,
                description TEXT,
                created_by TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            );
            
            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sale_date TEXT NOT NULL DEFAULT (date('now')),
                product_id TEXT NOT NULL REFERENCES products(product_id),
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                total_amount REAL NOT NULL,
                customer_name TEXT,
                customer_phone TEXT,
                payment_mode TEXT,
                created_by TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            );
        """)
        
        # Create default admin user
        admin_hash = hashlib.sha256("admin123".encode()).hexdigest()
        con.execute("""
            INSERT OR IGNORE INTO users(username, password_hash, role, full_name)
            VALUES ('admin', ?, 'admin', 'Administrator')
        """, (admin_hash,))
        
        # Create default users
        user_hash = hashlib.sha256("user123".encode()).hexdigest()
        con.execute("""
            INSERT OR IGNORE INTO users(username, password_hash, role, full_name)
            VALUES ('manager', ?, 'manager', 'Shop Manager')
        """, (user_hash,))
        
        con.execute("""
            INSERT OR IGNORE INTO users(username, password_hash, role, full_name)
            VALUES ('user1', ?, 'user', 'Sales Person')
        """, (user_hash,))
        
        con.commit()
        con.close()
        
    def show_login(self):
        """Display login screen."""
        for widget in self.root.winfo_children():
            widget.destroy()
            
        self.root.configure(bg=self.colors['primary'])
        
        login_frame = tk.Frame(self.root, bg='white', padx=50, pady=40, relief='raised', bd=3)
        login_frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        # Logo/Title
        tk.Label(login_frame, text="📱", font=('Arial', 60), bg='white').pack(pady=5)
        tk.Label(login_frame, text="MOBILE SHOP", font=('Arial', 24, 'bold'), 
                bg='white', fg=self.colors['primary']).pack(pady=5)
        tk.Label(login_frame, text="Management System", font=('Arial', 14), 
                bg='white', fg=self.colors['secondary']).pack(pady=(0, 30))
        
        # Login form
        form_frame = tk.Frame(login_frame, bg='white')
        form_frame.pack(pady=10)
        
        tk.Label(form_frame, text="Username:", font=self.fonts['bold'], 
                bg='white').grid(row=0, column=0, sticky='w', pady=8, padx=5)
        username_entry = tk.Entry(form_frame, font=self.fonts['normal'], width=25, bd=2)
        username_entry.grid(row=0, column=1, pady=8, padx=10)
        
        tk.Label(form_frame, text="Password:", font=self.fonts['bold'], 
                bg='white').grid(row=1, column=0, sticky='w', pady=8, padx=5)
        password_entry = tk.Entry(form_frame, font=self.fonts['normal'], 
                                 width=25, show='●', bd=2)
        password_entry.grid(row=1, column=1, pady=8, padx=10)
        
        def attempt_login():
            username = username_entry.get().strip()
            password = password_entry.get().strip()
            
            if not username or not password:
                messagebox.showerror("Error", "Please enter username and password!")
                return
            
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            
            con = sqlite3.connect(DB_PATH)
            con.row_factory = sqlite3.Row
            user = con.execute("""
                SELECT * FROM users 
                WHERE username = ? AND password_hash = ? AND is_active = 1
            """, (username, password_hash)).fetchone()
            con.close()
            
            if user:
                self.current_user = user['full_name']
                self.current_role = user['role']
                self.setup_main_ui()
            else:
                messagebox.showerror("Login Failed", "Invalid credentials!")
        
        tk.Button(login_frame, text="Login", command=attempt_login,
                 bg=self.colors['accent'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=40, pady=12).pack(pady=20)
        
        # Default credentials info
        info_text = "Default Login:\nAdmin: admin/admin123\nManager: manager/user123\nUser: user1/user123"
        tk.Label(login_frame, text=info_text, font=('Arial', 9), 
                bg='white', fg='gray', justify='left').pack(pady=10)
        
        password_entry.bind('<Return>', lambda e: attempt_login())
        username_entry.focus()
        
    def setup_main_ui(self):
        """Setup main application interface."""
        for widget in self.root.winfo_children():
            widget.destroy()
            
        self.root.configure(bg=self.colors['bg'])
        
        # Top bar
        top_bar = tk.Frame(self.root, bg=self.colors['primary'], height=70)
        top_bar.pack(fill=tk.X, side=tk.TOP)
        
        role_emoji = "👑" if self.current_role == 'admin' else "👤"
        tk.Label(top_bar, text=f"📱 MOBILE SHOP MANAGER", 
                font=('Arial', 22, 'bold'), bg=self.colors['primary'], 
                fg='white').pack(side=tk.LEFT, padx=30, pady=15)
        
        user_frame = tk.Frame(top_bar, bg=self.colors['primary'])
        user_frame.pack(side=tk.RIGHT, padx=30)
        
        tk.Label(user_frame, text=f"{role_emoji} {self.current_user} ({self.current_role.title()})", 
                font=self.fonts['normal'], bg=self.colors['primary'], 
                fg='white').pack(side=tk.LEFT, padx=10)
        
        ttk.Button(user_frame, text="🚪 Logout", 
                  command=self.logout).pack(side=tk.LEFT, padx=5)
        
        # Main content
        main_container = tk.Frame(self.root, bg=self.colors['bg'])
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.notebook = ttk.Notebook(main_container)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Setup all tabs
        self.setup_dashboard_tab()
        self.setup_attendance_tab()
        self.setup_salary_tab()
        self.setup_products_tab()
        self.setup_cash_tab()
        self.setup_reports_tab()
        
        if self.current_role == 'admin':
            self.setup_employees_tab()
            self.setup_users_tab()
    
    def logout(self):
        """Logout current user."""
        if messagebox.askyesno("Logout", "Are you sure you want to logout?"):
            self.current_user = None
            self.current_role = None
            self.show_login()
    
    def get_db(self):
        """Get database connection."""
        con = sqlite3.connect(DB_PATH)
        con.row_factory = sqlite3.Row
        return con
    
    def setup_dashboard_tab(self):
        """Setup dashboard with key metrics."""
        dash_tab = tk.Frame(self.notebook, bg=self.colors['bg'], padx=20, pady=20)
        self.notebook.add(dash_tab, text="🏠 Dashboard")
        
        tk.Label(dash_tab, text="Dashboard Overview", font=self.fonts['title'], 
                bg=self.colors['bg'], fg=self.colors['primary']).pack(anchor='w', pady=(0, 20))
        
        # Stats cards
        stats_frame = tk.Frame(dash_tab, bg=self.colors['bg'])
        stats_frame.pack(fill=tk.X, pady=10)
        
        self.total_employees_var = tk.StringVar(value="0")
        self.today_attendance_var = tk.StringVar(value="0")
        self.low_stock_var = tk.StringVar(value="0")
        self.today_cash_var = tk.StringVar(value="₹0")
        
        def create_stat_card(parent, title, value_var, color, icon=""):
            card = tk.Frame(parent, bg=self.colors['card_bg'], relief='raised', bd=2)
            card.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=10, pady=5)
            
            tk.Label(card, text=icon, font=('Arial', 30), 
                    bg=self.colors['card_bg']).pack(pady=(15, 5))
            tk.Label(card, text=title, font=self.fonts['heading'], 
                    bg=self.colors['card_bg'], fg=self.colors['dark_text']).pack()
            tk.Label(card, textvariable=value_var, font=('Arial', 28, 'bold'), 
                    bg=self.colors['card_bg'], fg=color).pack(pady=(5, 15))
            return card
        
        create_stat_card(stats_frame, "Total Employees", self.total_employees_var, 
                        self.colors['info'], "👥")
        create_stat_card(stats_frame, "Today's Attendance", self.today_attendance_var, 
                        self.colors['success'], "✓")
        create_stat_card(stats_frame, "Low Stock Items", self.low_stock_var, 
                        self.colors['warning'], "⚠")
        create_stat_card(stats_frame, "Today's Cash", self.today_cash_var, 
                        self.colors['primary'], "💰")
        
        # Recent activities
        activity_frame = tk.LabelFrame(dash_tab, text="Recent Stock Alerts", 
                                       font=self.fonts['heading'], bg=self.colors['card_bg'], 
                                       padx=15, pady=15)
        activity_frame.pack(fill=tk.BOTH, expand=True, pady=20)
        
        self.activity_text = scrolledtext.ScrolledText(activity_frame, height=12, 
                                                      font=self.fonts['normal'], 
                                                      bg=self.colors['bg'], wrap=tk.WORD)
        self.activity_text.pack(fill=tk.BOTH, expand=True)
        
        self.refresh_dashboard()
    
    def refresh_dashboard(self):
        """Refresh dashboard data."""
        con = self.get_db()
        today = date.today().strftime('%Y-%m-%d')
        
        # Get stats
        total_emp = con.execute("SELECT COUNT(*) FROM employees WHERE is_active = 1").fetchone()[0]
        today_att = con.execute("SELECT COUNT(*) FROM attendance WHERE date = ? AND status = 'Present'", 
                               (today,)).fetchone()[0]
        low_stock = con.execute("SELECT COUNT(*) FROM products WHERE stock_quantity <= threshold_quantity AND is_active = 1").fetchone()[0]
        
        # Today's cash (sales)
        today_cash = con.execute("""
            SELECT COALESCE(SUM(total_amount), 0) FROM sales WHERE sale_date = ?
        """, (today,)).fetchone()[0]
        
        self.total_employees_var.set(str(total_emp))
        self.today_attendance_var.set(f"{today_att}/{total_emp}")
        self.low_stock_var.set(str(low_stock))
        self.today_cash_var.set(f"₹{today_cash:,.2f}")
        
        # Show low stock items
        self.activity_text.delete('1.0', tk.END)
        low_stock_items = con.execute("""
            SELECT product_id, name, stock_quantity, threshold_quantity 
            FROM products 
            WHERE stock_quantity <= threshold_quantity AND is_active = 1 
            ORDER BY stock_quantity
        """).fetchall()
        
        if low_stock_items:
            self.activity_text.insert(tk.END, "⚠️ LOW STOCK ALERTS:\n\n", 'header')
            for item in low_stock_items:
                status = "🔴 CRITICAL" if item['stock_quantity'] == 0 else "⚠️ LOW"
                self.activity_text.insert(tk.END, 
                    f"{status} - {item['name']} (ID: {item['product_id']})\n"
                    f"   Current Stock: {item['stock_quantity']} | Threshold: {item['threshold_quantity']}\n\n")
        else:
            self.activity_text.insert(tk.END, "✅ All products are adequately stocked!")
        
        con.close()
    
    def setup_attendance_tab(self):
        """Setup attendance management tab."""
        att_tab = tk.Frame(self.notebook, bg=self.colors['bg'], padx=20, pady=20)
        self.notebook.add(att_tab, text="📋 Attendance")
        
        controls = tk.Frame(att_tab, bg=self.colors['bg'])
        controls.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(controls, text="Attendance Management", font=self.fonts['subtitle'], 
                bg=self.colors['bg'], fg=self.colors['primary']).pack(side=tk.LEFT)
        
        tk.Button(controls, text="✓ Mark Attendance", command=self.mark_attendance_dialog,
                 bg=self.colors['success'], fg='white', font=self.fonts['bold'], 
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(controls, text="📅 View History", command=self.view_attendance_history,
                 bg=self.colors['info'], fg='white', font=self.fonts['bold'], 
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.RIGHT, padx=5)
        
        # Date selector
        date_frame = tk.Frame(att_tab, bg=self.colors['bg'])
        date_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(date_frame, text="Date:", font=self.fonts['bold'], 
                bg=self.colors['bg']).pack(side=tk.LEFT, padx=5)
        
        self.att_date = DateEntry(date_frame, width=15, background=self.colors['primary'],
                                 foreground='white', borderwidth=2, font=self.fonts['normal'])
        self.att_date.pack(side=tk.LEFT, padx=5)
        
        tk.Button(date_frame, text="🔄 Refresh", command=self.refresh_attendance_table,
                 bg=self.colors['secondary'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.LEFT, padx=10)
        
        # Attendance table
        table_frame = tk.Frame(att_tab, bg=self.colors['card_bg'])
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        columns = ('Emp ID', 'Name', 'Status', 'Check-In', 'Check-Out', 'Notes')
        self.att_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=15)
        
        for col in columns:
            self.att_tree.heading(col, text=col)
            width = 100 if col in ['Emp ID', 'Status'] else (150 if col == 'Name' else 120)
            self.att_tree.column(col, width=width)
        
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.att_tree.yview)
        self.att_tree.configure(yscrollcommand=scrollbar.set)
        
        self.att_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.refresh_attendance_table()
    
    def mark_attendance_dialog(self):
        """Dialog to mark attendance."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Mark Attendance")
        dialog.geometry("500x600")
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="Mark Employee Attendance", 
                font=self.fonts['subtitle']).pack(pady=15)
        
        # Date
        date_frame = tk.Frame(dialog)
        date_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(date_frame, text="Date:", font=self.fonts['bold']).pack(side=tk.LEFT, padx=5)
        date_entry = DateEntry(date_frame, width=15, background=self.colors['primary'],
                              foreground='white', borderwidth=2)
        date_entry.pack(side=tk.LEFT, padx=5)
        
        # Employee selection
        con = self.get_db()
        employees = con.execute("""
            SELECT emp_id, name FROM employees WHERE is_active = 1 ORDER BY name
        """).fetchall()
        con.close()
        
        emp_frame = tk.LabelFrame(dialog, text="Select Employees", font=self.fonts['heading'],
                                 padx=15, pady=15)
        emp_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Create checkboxes for each employee
        emp_vars = {}
        status_vars = {}
        time_vars = {}
        
        canvas = tk.Canvas(emp_frame, bg='white')
        scrollbar = ttk.Scrollbar(emp_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg='white')
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        for emp in employees:
            emp_frame_row = tk.Frame(scrollable_frame, bg='white', pady=5)
            emp_frame_row.pack(fill=tk.X, padx=5)
            
            var = tk.BooleanVar()
            emp_vars[emp['emp_id']] = var
            
            tk.Checkbutton(emp_frame_row, text=f"{emp['name']} ({emp['emp_id']})",
                          variable=var, font=self.fonts['normal'], 
                          bg='white').pack(side=tk.LEFT)
            
            status_var = tk.StringVar(value='Present')
            status_vars[emp['emp_id']] = status_var
            status_menu = ttk.Combobox(emp_frame_row, textvariable=status_var, 
                                       values=['Present', 'Absent', 'Half-Day', 'Leave'],
                                       width=10, state='readonly')
            status_menu.pack(side=tk.LEFT, padx=10)
            
            time_var = tk.StringVar(value=datetime.now().strftime('%H:%M'))
            time_vars[emp['emp_id']] = time_var
            tk.Entry(emp_frame_row, textvariable=time_var, width=8).pack(side=tk.LEFT, padx=5)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        def save_attendance():
            selected_date = date_entry.get_date().strftime('%Y-%m-%d')
            marked_count = 0
            
            con = self.get_db()
            for emp_id, var in emp_vars.items():
                if var.get():
                    status = status_vars[emp_id].get()
                    time_in = time_vars[emp_id].get()
                    
                    try:
                        con.execute("""
                            INSERT OR REPLACE INTO attendance 
                            (emp_id, date, status, check_in_time, marked_by)
                            VALUES (?, ?, ?, ?, ?)
                        """, (emp_id, selected_date, status, time_in, self.current_user))
                        marked_count += 1
                    except Exception as e:
                        messagebox.showerror("Error", f"Failed to mark attendance for {emp_id}: {str(e)}")
            
            con.commit()
            con.close()
            
            if marked_count > 0:
                messagebox.showinfo("Success", f"Attendance marked for {marked_count} employee(s)!")
                self.refresh_attendance_table()
                self.refresh_dashboard()
                dialog.destroy()
            else:
                messagebox.showwarning("Warning", "No employees selected!")
        
        tk.Button(dialog, text="💾 Save Attendance", command=save_attendance,
                 bg=self.colors['success'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=30, pady=12).pack(pady=20)
    
    def refresh_attendance_table(self):
        """Refresh attendance table."""
        for item in self.att_tree.get_children():
            self.att_tree.delete(item)
        
        selected_date = self.att_date.get_date().strftime('%Y-%m-%d')
        
        con = self.get_db()
        records = con.execute("""
            SELECT a.*, e.name 
            FROM attendance a
            JOIN employees e ON a.emp_id = e.emp_id
            WHERE a.date = ?
            ORDER BY e.name
        """, (selected_date,)).fetchall()
        con.close()
        
        for rec in records:
            self.att_tree.insert('', tk.END, values=(
                rec['emp_id'],
                rec['name'],
                rec['status'],
                rec['check_in_time'] or '-',
                rec['check_out_time'] or '-',
                rec['notes'] or '-'
            ))
    
    def view_attendance_history(self):
        """View attendance history for an employee."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Attendance History")
        dialog.geometry("800x600")
        dialog.transient(self.root)
        
        tk.Label(dialog, text="Attendance History", font=self.fonts['subtitle']).pack(pady=15)
        
        # Employee selector
        control_frame = tk.Frame(dialog)
        control_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(control_frame, text="Employee:", font=self.fonts['bold']).pack(side=tk.LEFT, padx=5)
        
        con = self.get_db()
        employees = con.execute("""
            SELECT emp_id, name FROM employees WHERE is_active = 1 ORDER BY name
        """).fetchall()
        
        emp_var = tk.StringVar()
        emp_dict = {f"{e['name']} ({e['emp_id']})": e['emp_id'] for e in employees}
        
        emp_combo = ttk.Combobox(control_frame, textvariable=emp_var, 
                                values=list(emp_dict.keys()), width=30)
        emp_combo.pack(side=tk.LEFT, padx=5)
        
        # Date range
        tk.Label(control_frame, text="From:", font=self.fonts['bold']).pack(side=tk.LEFT, padx=(20, 5))
        from_date = DateEntry(control_frame, width=12, background=self.colors['primary'],
                             foreground='white', borderwidth=2)
        from_date.pack(side=tk.LEFT, padx=5)
        
        tk.Label(control_frame, text="To:", font=self.fonts['bold']).pack(side=tk.LEFT, padx=5)
        to_date = DateEntry(control_frame, width=12, background=self.colors['primary'],
                           foreground='white', borderwidth=2)
        to_date.pack(side=tk.LEFT, padx=5)
        
        # History table
        table_frame = tk.Frame(dialog)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        columns = ('Date', 'Status', 'Check-In', 'Check-Out', 'Notes')
        history_tree = ttk.Treeview(table_frame, columns=columns, show='headings')
        
        for col in columns:
            history_tree.heading(col, text=col)
            history_tree.column(col, width=150)
        
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=history_tree.yview)
        history_tree.configure(yscrollcommand=scrollbar.set)
        
        history_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        def load_history():
            for item in history_tree.get_children():
                history_tree.delete(item)
            
            if not emp_var.get():
                messagebox.showwarning("Warning", "Please select an employee!")
                return
            
            emp_id = emp_dict[emp_var.get()]
            from_dt = from_date.get_date().strftime('%Y-%m-%d')
            to_dt = to_date.get_date().strftime('%Y-%m-%d')
            
            records = con.execute("""
                SELECT * FROM attendance 
                WHERE emp_id = ? AND date BETWEEN ? AND ?
                ORDER BY date DESC
            """, (emp_id, from_dt, to_dt)).fetchall()
            
            for rec in records:
                history_tree.insert('', tk.END, values=(
                    rec['date'],
                    rec['status'],
                    rec['check_in_time'] or '-',
                    rec['check_out_time'] or '-',
                    rec['notes'] or '-'
                ))
        
        tk.Button(control_frame, text="🔍 Load", command=load_history,
                 bg=self.colors['info'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.LEFT, padx=10)
        
        con.close()
    
    def setup_salary_tab(self):
        """Setup salary tracking tab."""
        sal_tab = tk.Frame(self.notebook, bg=self.colors['bg'], padx=20, pady=20)
        self.notebook.add(sal_tab, text="💰 Salary")
        
        controls = tk.Frame(sal_tab, bg=self.colors['bg'])
        controls.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(controls, text="Salary Management", font=self.fonts['subtitle'],
                bg=self.colors['bg'], fg=self.colors['primary']).pack(side=tk.LEFT)
        
        tk.Button(controls, text="💵 Pay Salary", command=self.pay_salary_dialog,
                 bg=self.colors['success'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(controls, text="📊 View History", command=self.view_salary_history,
                 bg=self.colors['info'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.RIGHT, padx=5)
        
        # Employee salary table
        table_frame = tk.Frame(sal_tab, bg=self.colors['card_bg'])
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        columns = ('Emp ID', 'Name', 'Position', 'Monthly Salary', 'Salary Date', 'Last Payment')
        self.salary_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=15)
        
        for col in columns:
            self.salary_tree.heading(col, text=col)
            width = 100 if col == 'Emp ID' else (150 if col in ['Name', 'Position'] else 120)
            self.salary_tree.column(col, width=width)
        
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.salary_tree.yview)
        self.salary_tree.configure(yscrollcommand=scrollbar.set)
        
        self.salary_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.refresh_salary_table()
    
    def refresh_salary_table(self):
        """Refresh salary table."""
        for item in self.salary_tree.get_children():
            self.salary_tree.delete(item)
        
        con = self.get_db()
        employees = con.execute("""
            SELECT e.*, 
                   (SELECT MAX(payment_date) FROM salary_payments WHERE emp_id = e.emp_id) as last_payment
            FROM employees e
            WHERE e.is_active = 1
            ORDER BY e.name
        """).fetchall()
        con.close()
        
        for emp in employees:
            self.salary_tree.insert('', tk.END, values=(
                emp['emp_id'],
                emp['name'],
                emp['position'] or 'N/A',
                f"₹{emp['salary']:,.2f}",
                emp['salary_date'],
                emp['last_payment'] or 'Not Paid'
            ))
    
    def pay_salary_dialog(self):
        """Dialog to record salary payment."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Pay Salary")
        dialog.geometry("500x500")
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="Record Salary Payment", 
                font=self.fonts['subtitle']).pack(pady=15)
        
        frame = tk.Frame(dialog)
        frame.pack(padx=30, pady=20, fill=tk.BOTH, expand=True)
        
        # Employee selection
        tk.Label(frame, text="Employee:*", font=self.fonts['bold']).grid(row=0, column=0, 
                                                                         sticky='w', pady=8)
        
        con = self.get_db()
        employees = con.execute("""
            SELECT emp_id, name, salary FROM employees WHERE is_active = 1 ORDER BY name
        """).fetchall()
        
        emp_var = tk.StringVar()
        emp_dict = {f"{e['name']} ({e['emp_id']})": (e['emp_id'], e['salary']) 
                   for e in employees}
        
        emp_combo = ttk.Combobox(frame, textvariable=emp_var, values=list(emp_dict.keys()), 
                                width=30, state='readonly')
        emp_combo.grid(row=0, column=1, pady=8, padx=10)
        
        # Month and Year
        tk.Label(frame, text="Month:*", font=self.fonts['bold']).grid(row=1, column=0, 
                                                                       sticky='w', pady=8)
        months = ['January', 'February', 'March', 'April', 'May', 'June',
                 'July', 'August', 'September', 'October', 'November', 'December']
        month_var = tk.StringVar(value=datetime.now().strftime('%B'))
        month_combo = ttk.Combobox(frame, textvariable=month_var, values=months, 
                                  width=30, state='readonly')
        month_combo.grid(row=1, column=1, pady=8, padx=10)
        
        tk.Label(frame, text="Year:*", font=self.fonts['bold']).grid(row=2, column=0, 
                                                                      sticky='w', pady=8)
        year_var = tk.IntVar(value=datetime.now().year)
        year_spin = tk.Spinbox(frame, from_=2020, to=2030, textvariable=year_var, 
                              width=28, font=self.fonts['normal'])
        year_spin.grid(row=2, column=1, pady=8, padx=10)
        
        # Amount
        tk.Label(frame, text="Amount Paid:*", font=self.fonts['bold']).grid(row=3, column=0, 
                                                                            sticky='w', pady=8)
        amount_var = tk.StringVar()
        amount_entry = tk.Entry(frame, textvariable=amount_var, width=30, 
                               font=self.fonts['normal'])
        amount_entry.grid(row=3, column=1, pady=8, padx=10)
        
        def auto_fill_amount(*args):
            if emp_var.get():
                emp_id, salary = emp_dict[emp_var.get()]
                amount_var.set(str(salary))
        
        emp_combo.bind('<<ComboboxSelected>>', auto_fill_amount)
        
        # Payment Date
        tk.Label(frame, text="Payment Date:*", font=self.fonts['bold']).grid(row=4, column=0, 
                                                                             sticky='w', pady=8)
        payment_date = DateEntry(frame, width=28, background=self.colors['primary'],
                                foreground='white', borderwidth=2)
        payment_date.grid(row=4, column=1, pady=8, padx=10)
        
        # Notes
        tk.Label(frame, text="Notes:", font=self.fonts['bold']).grid(row=5, column=0, 
                                                                     sticky='w', pady=8)
        notes_entry = tk.Entry(frame, width=30, font=self.fonts['normal'])
        notes_entry.grid(row=5, column=1, pady=8, padx=10)
        
        def save_payment():
            if not emp_var.get() or not amount_var.get():
                messagebox.showerror("Error", "Please fill all required fields!")
                return
            
            try:
                emp_id, _ = emp_dict[emp_var.get()]
                amount = float(amount_var.get())
                month = month_var.get()
                year = year_var.get()
                pay_date = payment_date.get_date().strftime('%Y-%m-%d')
                notes = notes_entry.get().strip()
                
                con_save = self.get_db()
                con_save.execute("""
                    INSERT OR REPLACE INTO salary_payments 
                    (emp_id, month, year, amount_paid, payment_date, notes, paid_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (emp_id, month, year, amount, pay_date, notes, self.current_user))
                con_save.commit()
                con_save.close()
                
                messagebox.showinfo("Success", "Salary payment recorded successfully!")
                self.refresh_salary_table()
                dialog.destroy()
            except ValueError:
                messagebox.showerror("Error", "Invalid amount!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to record payment: {str(e)}")
        
        tk.Button(dialog, text="💵 Record Payment", command=save_payment,
                 bg=self.colors['success'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=30, pady=12).pack(pady=20)
        
        con.close()
    
    def view_salary_history(self):
        """View salary payment history."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Salary Payment History")
        dialog.geometry("900x600")
        dialog.transient(self.root)
        
        tk.Label(dialog, text="Salary Payment History", 
                font=self.fonts['subtitle']).pack(pady=15)
        
        # Filters
        filter_frame = tk.Frame(dialog)
        filter_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(filter_frame, text="Employee:", font=self.fonts['bold']).pack(side=tk.LEFT, padx=5)
        
        con = self.get_db()
        employees = con.execute("""
            SELECT emp_id, name FROM employees ORDER BY name
        """).fetchall()
        
        emp_var = tk.StringVar(value='All')
        emp_dict = {'All': None}
        emp_dict.update({f"{e['name']} ({e['emp_id']})": e['emp_id'] for e in employees})
        
        emp_combo = ttk.Combobox(filter_frame, textvariable=emp_var, 
                                values=list(emp_dict.keys()), width=25)
        emp_combo.pack(side=tk.LEFT, padx=5)
        
        # History table
        table_frame = tk.Frame(dialog)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        columns = ('Emp ID', 'Name', 'Month', 'Year', 'Amount', 'Payment Date', 'Paid By')
        history_tree = ttk.Treeview(table_frame, columns=columns, show='headings')
        
        for col in columns:
            history_tree.heading(col, text=col)
            width = 100 if col in ['Emp ID', 'Month', 'Year'] else 130
            history_tree.column(col, width=width)
        
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=history_tree.yview)
        history_tree.configure(yscrollcommand=scrollbar.set)
        
        history_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        def load_history():
            for item in history_tree.get_children():
                history_tree.delete(item)
            
            emp_id = emp_dict[emp_var.get()]
            
            if emp_id:
                records = con.execute("""
                    SELECT sp.*, e.name 
                    FROM salary_payments sp
                    JOIN employees e ON sp.emp_id = e.emp_id
                    WHERE sp.emp_id = ?
                    ORDER BY sp.year DESC, sp.payment_date DESC
                """, (emp_id,)).fetchall()
            else:
                records = con.execute("""
                    SELECT sp.*, e.name 
                    FROM salary_payments sp
                    JOIN employees e ON sp.emp_id = e.emp_id
                    ORDER BY sp.year DESC, sp.payment_date DESC
                """).fetchall()
            
            for rec in records:
                history_tree.insert('', tk.END, values=(
                    rec['emp_id'],
                    rec['name'],
                    rec['month'],
                    rec['year'],
                    f"₹{rec['amount_paid']:,.2f}",
                    rec['payment_date'],
                    rec['paid_by'] or 'N/A'
                ))
        
        tk.Button(filter_frame, text="🔍 Load", command=load_history,
                 bg=self.colors['info'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.LEFT, padx=10)
        
        load_history()
        con.close()
    
    def setup_products_tab(self):
        """Setup products/stock management tab."""
        prod_tab = tk.Frame(self.notebook, bg=self.colors['bg'], padx=20, pady=20)
        self.notebook.add(prod_tab, text="📦 Products")
        
        controls = tk.Frame(prod_tab, bg=self.colors['bg'])
        controls.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(controls, text="Product & Stock Management", font=self.fonts['subtitle'],
                bg=self.colors['bg'], fg=self.colors['primary']).pack(side=tk.LEFT)
        
        tk.Button(controls, text="➕ Add Product", command=self.add_product_dialog,
                 bg=self.colors['accent'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(controls, text="📥 Stock In", command=self.stock_in_dialog,
                 bg=self.colors['success'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(controls, text="📤 Stock Out", command=self.stock_out_dialog,
                 bg=self.colors['warning'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.RIGHT, padx=5)
        
        if self.current_role == 'admin':
            tk.Button(controls, text="✏️ Edit", command=self.edit_product,
                     bg=self.colors['info'], fg='white', font=self.fonts['bold'],
                     relief='flat', cursor='hand2', padx=15).pack(side=tk.RIGHT, padx=5)
        
        # Products table
        table_frame = tk.Frame(prod_tab, bg=self.colors['card_bg'])
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        columns = ('ID', 'Product ID', 'Name', 'Brand', 'Category', 'Stock', 'Threshold', 'Price', 'Status')
        self.products_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=15)
        
        for col in columns:
            self.products_tree.heading(col, text=col)
            if col == 'Name':
                width = 200
            elif col in ['ID', 'Stock', 'Threshold']:
                width = 80
            elif col == 'Product ID':
                width = 120
            else:
                width = 100
            self.products_tree.column(col, width=width)
        
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.products_tree.yview)
        self.products_tree.configure(yscrollcommand=scrollbar.set)
        
        self.products_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.refresh_products_table()
    
    def refresh_products_table(self):
        """Refresh products table."""
        for item in self.products_tree.get_children():
            self.products_tree.delete(item)
        
        con = self.get_db()
        products = con.execute("""
            SELECT * FROM products WHERE is_active = 1 ORDER BY name
        """).fetchall()
        con.close()
        
        for prod in products:
            status = "🔴 LOW" if prod['stock_quantity'] <= prod['threshold_quantity'] else "✓ OK"
            
            self.products_tree.insert('', tk.END, values=(
                prod['id'],
                prod['product_id'],
                prod['name'],
                prod['brand'] or 'N/A',
                prod['category'] or 'N/A',
                prod['stock_quantity'],
                prod['threshold_quantity'],
                f"₹{prod['price']:,.2f}",
                status
            ))
    
    def add_product_dialog(self):
        """Dialog to add new product."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Add New Product")
        dialog.geometry("550x700")
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="Add New Product", font=self.fonts['subtitle']).pack(pady=15)
        
        frame = tk.Frame(dialog)
        frame.pack(padx=30, pady=10, fill=tk.BOTH, expand=True)
        
        fields = [
            ("Product ID:*", "product_id"),
            ("Name:*", "name"),
            ("Brand:", "brand"),
            ("Model:", "model"),
            ("Category:", "category"),
            ("Initial Stock:*", "stock"),
            ("Threshold Qty:*", "threshold"),
            ("Selling Price:*", "price"),
            ("Cost Price:", "cost"),
            ("Description:", "description")
        ]
        
        entries = {}
        for i, (label, key) in enumerate(fields):
            tk.Label(frame, text=label, font=self.fonts['bold']).grid(row=i, column=0, 
                                                                       sticky='w', pady=5)
            if key == "description":
                entries[key] = tk.Text(frame, width=30, height=3, font=self.fonts['normal'])
                entries[key].grid(row=i, column=1, pady=5, padx=10)
            else:
                entries[key] = tk.Entry(frame, width=35, font=self.fonts['normal'])
                entries[key].grid(row=i, column=1, pady=5, padx=10)
        
        # Set defaults
        entries['threshold'].insert(0, '5')
        entries['stock'].insert(0, '0')
        
        def save_product():
            try:
                product_id = entries['product_id'].get().strip()
                name = entries['name'].get().strip()
                stock = int(entries['stock'].get())
                threshold = int(entries['threshold'].get())
                price = float(entries['price'].get())
                
                if not all([product_id, name]):
                    messagebox.showerror("Error", "Product ID and Name are required!")
                    return
                
                con = self.get_db()
                con.execute("""
                    INSERT INTO products 
                    (product_id, name, brand, model, category, stock_quantity, 
                     threshold_quantity, price, cost_price, description)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    product_id, name,
                    entries['brand'].get().strip() or None,
                    entries['model'].get().strip() or None,
                    entries['category'].get().strip() or None,
                    stock, threshold, price,
                    float(entries['cost'].get()) if entries['cost'].get().strip() else None,
                    entries['description'].get('1.0', tk.END).strip() or None
                ))
                
                # Record initial stock transaction
                if stock > 0:
                    con.execute("""
                        INSERT INTO stock_transactions 
                        (product_id, transaction_type, quantity, notes, created_by)
                        VALUES (?, 'IN', ?, 'Initial Stock', ?)
                    """, (product_id, stock, self.current_user))
                
                con.commit()
                con.close()
                
                messagebox.showinfo("Success", "Product added successfully!")
                self.refresh_products_table()
                self.refresh_dashboard()
                dialog.destroy()
            except ValueError:
                messagebox.showerror("Error", "Invalid numeric values!")
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Product ID already exists!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to add product: {str(e)}")
        
        tk.Button(dialog, text="💾 Add Product", command=save_product,
                 bg=self.colors['accent'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=30, pady=12).pack(pady=20)
    
    def stock_in_dialog(self):
        """Dialog to add stock."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Stock In")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="Add Stock", font=self.fonts['subtitle']).pack(pady=15)
        
        frame = tk.Frame(dialog)
        frame.pack(padx=30, pady=20, fill=tk.BOTH, expand=True)
        
        # Product selection
        tk.Label(frame, text="Product:*", font=self.fonts['bold']).grid(row=0, column=0, 
                                                                        sticky='w', pady=10)
        
        con = self.get_db()
        products = con.execute("""
            SELECT product_id, name, stock_quantity FROM products WHERE is_active = 1 ORDER BY name
        """).fetchall()
        
        prod_var = tk.StringVar()
        prod_dict = {f"{p['name']} ({p['product_id']}) - Stock: {p['stock_quantity']}": 
                    p['product_id'] for p in products}
        
        prod_combo = ttk.Combobox(frame, textvariable=prod_var, values=list(prod_dict.keys()),
                                 width=40, state='readonly')
        prod_combo.grid(row=0, column=1, pady=10, padx=10)
        
        tk.Label(frame, text="Quantity:*", font=self.fonts['bold']).grid(row=1, column=0, 
                                                                         sticky='w', pady=10)
        qty_entry = tk.Entry(frame, width=42, font=self.fonts['normal'])
        qty_entry.grid(row=1, column=1, pady=10, padx=10)
        
        tk.Label(frame, text="Notes:", font=self.fonts['bold']).grid(row=2, column=0, 
                                                                     sticky='w', pady=10)
        notes_entry = tk.Entry(frame, width=42, font=self.fonts['normal'])
        notes_entry.grid(row=2, column=1, pady=10, padx=10)
        
        def save_stock_in():
            if not prod_var.get() or not qty_entry.get().strip():
                messagebox.showerror("Error", "Please fill all required fields!")
                return
            
            try:
                product_id = prod_dict[prod_var.get()]
                quantity = int(qty_entry.get())
                notes = notes_entry.get().strip()
                
                if quantity <= 0:
                    messagebox.showerror("Error", "Quantity must be positive!")
                    return
                
                con_save = self.get_db()
                
                # Update stock
                con_save.execute("""
                    UPDATE products SET stock_quantity = stock_quantity + ?
                    WHERE product_id = ?
                """, (quantity, product_id))
                
                # Record transaction
                con_save.execute("""
                    INSERT INTO stock_transactions 
                    (product_id, transaction_type, quantity, notes, created_by)
                    VALUES (?, 'IN', ?, ?, ?)
                """, (product_id, quantity, notes, self.current_user))
                
                con_save.commit()
                con_save.close()
                
                messagebox.showinfo("Success", f"Added {quantity} units to stock!")
                self.refresh_products_table()
                self.refresh_dashboard()
                dialog.destroy()
            except ValueError:
                messagebox.showerror("Error", "Invalid quantity!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update stock: {str(e)}")
        
        tk.Button(dialog, text="📥 Add Stock", command=save_stock_in,
                 bg=self.colors['success'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=30, pady=12).pack(pady=20)
        
        con.close()
    
    def stock_out_dialog(self):
        """Dialog to remove stock."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Stock Out")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="Remove Stock", font=self.fonts['subtitle']).pack(pady=15)
        
        frame = tk.Frame(dialog)
        frame.pack(padx=30, pady=20, fill=tk.BOTH, expand=True)
        
        tk.Label(frame, text="Product:*", font=self.fonts['bold']).grid(row=0, column=0, 
                                                                        sticky='w', pady=10)
        
        con = self.get_db()
        products = con.execute("""
            SELECT product_id, name, stock_quantity FROM products WHERE is_active = 1 ORDER BY name
        """).fetchall()
        
        prod_var = tk.StringVar()
        prod_dict = {f"{p['name']} ({p['product_id']}) - Stock: {p['stock_quantity']}": 
                    (p['product_id'], p['stock_quantity']) for p in products}
        
        prod_combo = ttk.Combobox(frame, textvariable=prod_var, values=list(prod_dict.keys()),
                                 width=40, state='readonly')
        prod_combo.grid(row=0, column=1, pady=10, padx=10)
        
        tk.Label(frame, text="Quantity:*", font=self.fonts['bold']).grid(row=1, column=0, 
                                                                         sticky='w', pady=10)
        qty_entry = tk.Entry(frame, width=42, font=self.fonts['normal'])
        qty_entry.grid(row=1, column=1, pady=10, padx=10)
        
        tk.Label(frame, text="Notes:", font=self.fonts['bold']).grid(row=2, column=0, 
                                                                     sticky='w', pady=10)
        notes_entry = tk.Entry(frame, width=42, font=self.fonts['normal'])
        notes_entry.grid(row=2, column=1, pady=10, padx=10)
        
        def save_stock_out():
            if not prod_var.get() or not qty_entry.get().strip():
                messagebox.showerror("Error", "Please fill all required fields!")
                return
            
            try:
                product_id, current_stock = prod_dict[prod_var.get()]
                quantity = int(qty_entry.get())
                notes = notes_entry.get().strip()
                
                if quantity <= 0:
                    messagebox.showerror("Error", "Quantity must be positive!")
                    return
                
                if quantity > current_stock:
                    messagebox.showerror("Error", f"Insufficient stock! Available: {current_stock}")
                    return
                
                con_save = self.get_db()
                
                # Update stock
                con_save.execute("""
                    UPDATE products SET stock_quantity = stock_quantity - ?
                    WHERE product_id = ?
                """, (quantity, product_id))
                
                # Record transaction
                con_save.execute("""
                    INSERT INTO stock_transactions 
                    (product_id, transaction_type, quantity, notes, created_by)
                    VALUES (?, 'OUT', ?, ?, ?)
                """, (product_id, quantity, notes, self.current_user))
                
                con_save.commit()
                con_save.close()
                
                messagebox.showinfo("Success", f"Removed {quantity} units from stock!")
                self.refresh_products_table()
                self.refresh_dashboard()
                dialog.destroy()
            except ValueError:
                messagebox.showerror("Error", "Invalid quantity!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update stock: {str(e)}")
        
        tk.Button(dialog, text="📤 Remove Stock", command=save_stock_out,
                 bg=self.colors['warning'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=30, pady=12).pack(pady=20)
        
        con.close()
    
    def edit_product(self):
        """Edit selected product (Admin only)."""
        if self.current_role != 'admin':
            return
        
        selection = self.products_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a product to edit!")
            return
        
        item = self.products_tree.item(selection[0])
        prod_id = item['values'][0]
        
        con = self.get_db()
        product = con.execute("SELECT * FROM products WHERE id = ?", (prod_id,)).fetchone()
        con.close()
        
        dialog = tk.Toplevel(self.root)
        dialog.title("Edit Product")
        dialog.geometry("550x700")
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="Edit Product", font=self.fonts['subtitle']).pack(pady=15)
        
        frame = tk.Frame(dialog)
        frame.pack(padx=30, pady=10, fill=tk.BOTH, expand=True)
        
        fields = [
            ("Product ID:", "product_id", product['product_id'], False),
            ("Name:*", "name", product['name'], True),
            ("Brand:", "brand", product['brand'], True),
            ("Model:", "model", product['model'], True),
            ("Category:", "category", product['category'], True),
            ("Threshold Qty:*", "threshold", product['threshold_quantity'], True),
            ("Selling Price:*", "price", product['price'], True),
            ("Cost Price:", "cost", product['cost_price'], True),
        ]
        
        entries = {}
        for i, (label, key, value, editable) in enumerate(fields):
            tk.Label(frame, text=label, font=self.fonts['bold']).grid(row=i, column=0, 
                                                                       sticky='w', pady=5)
            entries[key] = tk.Entry(frame, width=35, font=self.fonts['normal'])
            entries[key].grid(row=i, column=1, pady=5, padx=10)
            if value:
                entries[key].insert(0, str(value))
            if not editable:
                entries[key].config(state='readonly')
        
        def update_product():
            try:
                name = entries['name'].get().strip()
                threshold = int(entries['threshold'].get())
                price = float(entries['price'].get())
                
                if not name:
                    messagebox.showerror("Error", "Name is required!")
                    return
                
                con_update = self.get_db()
                con_update.execute("""
                    UPDATE products SET 
                    name = ?, brand = ?, model = ?, category = ?,
                    threshold_quantity = ?, price = ?, cost_price = ?
                    WHERE id = ?
                """, (
                    name,
                    entries['brand'].get().strip() or None,
                    entries['model'].get().strip() or None,
                    entries['category'].get().strip() or None,
                    threshold, price,
                    float(entries['cost'].get()) if entries['cost'].get().strip() else None,
                    prod_id
                ))
                con_update.commit()
                con_update.close()
                
                messagebox.showinfo("Success", "Product updated successfully!")
                self.refresh_products_table()
                dialog.destroy()
            except ValueError:
                messagebox.showerror("Error", "Invalid numeric values!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update product: {str(e)}")
        
        tk.Button(dialog, text="💾 Update Product", command=update_product,
                 bg=self.colors['info'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=30, pady=12).pack(pady=20)
    
    def setup_cash_tab(self):
        """Setup cash denomination management tab - THE WOW FACTOR!"""
        cash_tab = tk.Frame(self.notebook, bg=self.colors['bg'], padx=20, pady=20)
        self.notebook.add(cash_tab, text="💵 Cash Register")
        
        # Title
        title_frame = tk.Frame(cash_tab, bg=self.colors['primary'], relief='raised', bd=3)
        title_frame.pack(fill=tk.X, pady=(0, 20))
        
        tk.Label(title_frame, text="💰 CASH DENOMINATION MANAGER 💰", 
                font=('Arial', 20, 'bold'), bg=self.colors['primary'], 
                fg='white', pady=15).pack()
        
        # Main content in two columns
        content_frame = tk.Frame(cash_tab, bg=self.colors['bg'])
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # LEFT SIDE - Denomination Entry
        left_panel = tk.Frame(content_frame, bg=self.colors['card_bg'], relief='raised', bd=2)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        tk.Label(left_panel, text="💵 Count Your Cash", font=self.fonts['heading'],
                bg=self.colors['card_bg'], fg=self.colors['primary']).pack(pady=15)
        
        # Date selector
        date_frame = tk.Frame(left_panel, bg=self.colors['card_bg'])
        date_frame.pack(pady=10)
        
        tk.Label(date_frame, text="Date:", font=self.fonts['bold'],
                bg=self.colors['card_bg']).pack(side=tk.LEFT, padx=5)
        self.cash_date = DateEntry(date_frame, width=15, background=self.colors['primary'],
                                   foreground='white', borderwidth=2)
        self.cash_date.pack(side=tk.LEFT, padx=5)
        
        # Denomination inputs with awesome styling
        denom_frame = tk.Frame(left_panel, bg=self.colors['card_bg'])
        denom_frame.pack(pady=20, padx=30, fill=tk.BOTH, expand=True)
        
        denominations = [2000, 500, 200, 100, 50, 20, 10, 5, 2, 1]
        self.denom_vars = {}
        self.denom_total_vars = {}
        
        # Header
        tk.Label(denom_frame, text="Note/Coin", font=self.fonts['bold'],
                bg=self.colors['card_bg'], fg=self.colors['primary']).grid(row=0, column=0, pady=5)
        tk.Label(denom_frame, text="×  Quantity", font=self.fonts['bold'],
                bg=self.colors['card_bg'], fg=self.colors['primary']).grid(row=0, column=1, pady=5)
        tk.Label(denom_frame, text="= Total", font=self.fonts['bold'],
                bg=self.colors['card_bg'], fg=self.colors['primary']).grid(row=0, column=2, pady=5)
        
        def update_totals(*args):
            grand_total = 0
            for denom in denominations:
                qty = self.denom_vars[denom].get()
                try:
                    qty_int = int(qty) if qty else 0
                    total = denom * qty_int
                    self.denom_total_vars[denom].set(f"₹{total:,.0f}")
                    grand_total += total
                except:
                    self.denom_total_vars[denom].set("₹0")
            
            self.grand_total_var.set(f"₹{grand_total:,.2f}")
        
        for i, denom in enumerate(denominations, start=1):
            # Denomination label with color coding
            color = self.colors['success'] if denom >= 100 else self.colors['info']
            denom_label = tk.Label(denom_frame, text=f"₹{denom}", 
                                  font=('Arial', 14, 'bold'),
                                  bg=color, fg='white', width=8, relief='raised', bd=2)
            denom_label.grid(row=i, column=0, pady=3, padx=5, sticky='ew')
            
            # Quantity entry
            var = tk.StringVar(value="0")
            self.denom_vars[denom] = var
            var.trace('w', update_totals)
            
            entry = tk.Entry(denom_frame, textvariable=var, width=10, 
                           font=('Arial', 12, 'bold'), justify='center',
                           relief='solid', bd=2)
            entry.grid(row=i, column=1, pady=3, padx=5)
            
            # Total label
            total_var = tk.StringVar(value="₹0")
            self.denom_total_vars[denom] = total_var
            total_label = tk.Label(denom_frame, textvariable=total_var,
                                  font=('Arial', 12, 'bold'),
                                  bg=self.colors['bg'], fg=self.colors['dark_text'],
                                  width=12, relief='sunken', bd=2)
            total_label.grid(row=i, column=2, pady=3, padx=5)
        
        # Grand Total Display
        total_display_frame = tk.Frame(left_panel, bg=self.colors['accent'], 
                                      relief='raised', bd=5)
        total_display_frame.pack(fill=tk.X, pady=20, padx=20)
        
        tk.Label(total_display_frame, text="TOTAL CASH", 
                font=('Arial', 14, 'bold'), bg=self.colors['accent'], 
                fg='white').pack(pady=(10, 5))
        
        self.grand_total_var = tk.StringVar(value="₹0.00")
        tk.Label(total_display_frame, textvariable=self.grand_total_var,
                font=('Arial', 32, 'bold'), bg=self.colors['accent'], 
                fg='white').pack(pady=(5, 10))
        
        # Buttons
        btn_frame = tk.Frame(left_panel, bg=self.colors['card_bg'])
        btn_frame.pack(pady=15)
        
        tk.Button(btn_frame, text="💾 Save Count", command=self.save_cash_count,
                 bg=self.colors['success'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=25, pady=10).pack(side=tk.LEFT, padx=5)
        
        tk.Button(btn_frame, text="🔄 Clear", command=self.clear_cash_count,
                 bg=self.colors['warning'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=25, pady=10).pack(side=tk.LEFT, padx=5)
        
        # RIGHT SIDE - Summary & Transactions
        right_panel = tk.Frame(content_frame, bg=self.colors['card_bg'], relief='raised', bd=2)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        
        tk.Label(right_panel, text="📊 Cash Summary", font=self.fonts['heading'],
                bg=self.colors['card_bg'], fg=self.colors['primary']).pack(pady=15)
        
        # Summary cards
        summary_frame = tk.Frame(right_panel, bg=self.colors['card_bg'])
        summary_frame.pack(fill=tk.X, pady=10, padx=20)
        
        self.opening_var = tk.StringVar(value="₹0")
        self.deposits_var = tk.StringVar(value="₹0")
        self.withdrawals_var = tk.StringVar(value="₹0")
        self.balance_var = tk.StringVar(value="₹0")
        
        def create_summary_card(parent, title, var, color):
            card = tk.Frame(parent, bg=color, relief='raised', bd=3)
            card.pack(fill=tk.X, pady=5)
            tk.Label(card, text=title, font=self.fonts['bold'],
                    bg=color, fg='white').pack(pady=(8, 2))
            tk.Label(card, textvariable=var, font=('Arial', 18, 'bold'),
                    bg=color, fg='white').pack(pady=(2, 8))
        
        create_summary_card(summary_frame, "Opening Balance", self.opening_var, self.colors['info'])
        create_summary_card(summary_frame, "Total Deposits", self.deposits_var, self.colors['success'])
        create_summary_card(summary_frame, "Total Withdrawals", self.withdrawals_var, self.colors['warning'])
        create_summary_card(summary_frame, "Current Balance", self.balance_var, self.colors['primary'])
        
        # Quick transactions
        trans_frame = tk.LabelFrame(right_panel, text="Quick Transactions", 
                                   font=self.fonts['heading'], bg=self.colors['card_bg'],
                                   padx=15, pady=10)
        trans_frame.pack(fill=tk.X, pady=10, padx=20)
        
        trans_input_frame = tk.Frame(trans_frame, bg=self.colors['card_bg'])
        trans_input_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(trans_input_frame, text="Amount:", font=self.fonts['bold'],
                bg=self.colors['card_bg']).pack(side=tk.LEFT, padx=5)
        
        self.trans_amount_var = tk.StringVar()
        tk.Entry(trans_input_frame, textvariable=self.trans_amount_var, 
                width=15, font=self.fonts['normal']).pack(side=tk.LEFT, padx=5)
        
        trans_btn_frame = tk.Frame(trans_frame, bg=self.colors['card_bg'])
        trans_btn_frame.pack(fill=tk.X, pady=10)
        
        tk.Button(trans_btn_frame, text="➕ Deposit", command=lambda: self.quick_transaction('DEPOSIT'),
                 bg=self.colors['success'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15, pady=8).pack(side=tk.LEFT, padx=5)
        
        tk.Button(trans_btn_frame, text="➖ Withdraw", command=lambda: self.quick_transaction('WITHDRAWAL'),
                 bg=self.colors['warning'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15, pady=8).pack(side=tk.LEFT, padx=5)
        
        # Recent transactions
        recent_frame = tk.LabelFrame(right_panel, text="Recent Transactions",
                                    font=self.fonts['heading'], bg=self.colors['card_bg'],
                                    padx=10, pady=10)
        recent_frame.pack(fill=tk.BOTH, expand=True, pady=10, padx=20)
        
        self.recent_trans_text = scrolledtext.ScrolledText(recent_frame, height=8,
                                                          font=self.fonts['normal'],
                                                          bg=self.colors['bg'], wrap=tk.WORD)
        self.recent_trans_text.pack(fill=tk.BOTH, expand=True)
        
        self.refresh_cash_summary()
    
    def save_cash_count(self):
        """Save cash denomination count."""
        selected_date = self.cash_date.get_date().strftime('%Y-%m-%d')
        
        con = self.get_db()
        
        # Delete existing counts for this date
        con.execute("DELETE FROM cash_register WHERE date = ?", (selected_date,))
        
        total_amount = 0
        for denom, var in self.denom_vars.items():
            try:
                qty = int(var.get()) if var.get() else 0
                if qty > 0:
                    total = denom * qty
                    total_amount += total
                    
                    con.execute("""
                        INSERT INTO cash_register (date, denomination, quantity, total, created_by)
                        VALUES (?, ?, ?, ?, ?)
                    """, (selected_date, denom, qty, total, self.current_user))
            except:
                pass
        
        # Record as closing transaction
        con.execute("""
            INSERT INTO cash_transactions (date, type, amount, description, created_by)
            VALUES (?, 'CLOSING', ?, 'Daily cash count', ?)
        """, (selected_date, total_amount, self.current_user))
        
        con.commit()
        con.close()
        
        messagebox.showinfo("Success", f"Cash count saved!\nTotal: ₹{total_amount:,.2f}")
        self.refresh_cash_summary()
    
    def clear_cash_count(self):
        """Clear all denomination fields."""
        for var in self.denom_vars.values():
            var.set("0")
    
    def quick_transaction(self, trans_type):
        """Record quick deposit or withdrawal."""
        try:
            amount = float(self.trans_amount_var.get())
            if amount <= 0:
                messagebox.showerror("Error", "Amount must be positive!")
                return
            
            selected_date = self.cash_date.get_date().strftime('%Y-%m-%d')
            
            con = self.get_db()
            con.execute("""
                INSERT INTO cash_transactions (date, type, amount, created_by)
                VALUES (?, ?, ?, ?)
            """, (selected_date, trans_type, amount, self.current_user))
            con.commit()
            con.close()
            
            self.trans_amount_var.set("")
            messagebox.showinfo("Success", f"{trans_type.title()} of ₹{amount:,.2f} recorded!")
            self.refresh_cash_summary()
        except ValueError:
            messagebox.showerror("Error", "Invalid amount!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to record transaction: {str(e)}")
    
    def refresh_cash_summary(self):
        """Refresh cash summary and transactions."""
        selected_date = self.cash_date.get_date().strftime('%Y-%m-%d')
        
        con = self.get_db()
        
        # Get opening balance (closing of previous day or first opening)
        prev_date = (self.cash_date.get_date() - timedelta(days=1)).strftime('%Y-%m-%d')
        prev_closing = con.execute("""
            SELECT amount FROM cash_transactions 
            WHERE date = ? AND type = 'CLOSING'
            ORDER BY created_at DESC LIMIT 1
        """, (prev_date,)).fetchone()
        
        opening = prev_closing['amount'] if prev_closing else 0
        
        # Get today's transactions
        deposits = con.execute("""
            SELECT COALESCE(SUM(amount), 0) as total 
            FROM cash_transactions 
            WHERE date = ? AND type = 'DEPOSIT'
        """, (selected_date,)).fetchone()['total']
        
        withdrawals = con.execute("""
            SELECT COALESCE(SUM(amount), 0) as total 
            FROM cash_transactions 
            WHERE date = ? AND type = 'WITHDRAWAL'
        """, (selected_date,)).fetchone()['total']
        
        closing = con.execute("""
            SELECT amount FROM cash_transactions 
            WHERE date = ? AND type = 'CLOSING'
            ORDER BY created_at DESC LIMIT 1
        """, (selected_date,)).fetchone()
        
        current_balance = closing['amount'] if closing else (opening + deposits - withdrawals)
        
        self.opening_var.set(f"₹{opening:,.2f}")
        self.deposits_var.set(f"₹{deposits:,.2f}")
        self.withdrawals_var.set(f"₹{withdrawals:,.2f}")
        self.balance_var.set(f"₹{current_balance:,.2f}")
        
        # Show recent transactions
        self.recent_trans_text.delete('1.0', tk.END)
        recent = con.execute("""
            SELECT * FROM cash_transactions 
            WHERE date = ?
            ORDER BY created_at DESC LIMIT 10
        """, (selected_date,)).fetchall()
        
        if recent:
            for trans in recent:
                symbol = "➕" if trans['type'] in ['OPENING', 'DEPOSIT', 'CLOSING'] else "➖"
                self.recent_trans_text.insert(tk.END, 
                    f"{symbol} {trans['type']}: ₹{trans['amount']:,.2f}\n"
                    f"   {trans['description'] or ''}\n"
                    f"   {trans['created_at']}\n\n")
        else:
            self.recent_trans_text.insert(tk.END, "No transactions for this date.")
        
        con.close()
        self.refresh_dashboard()
    
    def setup_reports_tab(self):
        """Setup reports tab with daily, weekly, monthly reports."""
        reports_tab = tk.Frame(self.notebook, bg=self.colors['bg'], padx=10, pady=10)
        self.notebook.add(reports_tab, text="📊 Reports")
        
        # Create sub-tabs
        report_notebook = ttk.Notebook(reports_tab)
        report_notebook.pack(fill=tk.BOTH, expand=True)
        
        # Daily Report
        daily_tab = tk.Frame(report_notebook, bg=self.colors['bg'], padx=15, pady=15)
        report_notebook.add(daily_tab, text="Daily")
        self.setup_daily_report(daily_tab)
        
        # Weekly Report
        weekly_tab = tk.Frame(report_notebook, bg=self.colors['bg'], padx=15, pady=15)
        report_notebook.add(weekly_tab, text="Weekly")
        self.setup_weekly_report(weekly_tab)
        
        # Monthly Report
        monthly_tab = tk.Frame(report_notebook, bg=self.colors['bg'], padx=15, pady=15)
        report_notebook.add(monthly_tab, text="Monthly")
        self.setup_monthly_report(monthly_tab)
    
    def setup_daily_report(self, parent):
        """Setup daily report UI."""
        controls = tk.Frame(parent, bg=self.colors['bg'])
        controls.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(controls, text="Daily Activity Report", font=self.fonts['subtitle'],
                bg=self.colors['bg'], fg=self.colors['primary']).pack(side=tk.LEFT)
        
        tk.Label(controls, text="Date:", font=self.fonts['bold'],
                bg=self.colors['bg']).pack(side=tk.LEFT, padx=(20, 5))
        
        daily_date = DateEntry(controls, width=12, background=self.colors['primary'],
                              foreground='white', borderwidth=2)
        daily_date.pack(side=tk.LEFT, padx=5)
        
        # Stats frame
        stats_frame = tk.Frame(parent, bg=self.colors['bg'])
        stats_frame.pack(fill=tk.X, pady=15)
        
        attendance_var = tk.StringVar(value="0")
        stock_in_var = tk.StringVar(value="0")
        stock_out_var = tk.StringVar(value="0")
        cash_var = tk.StringVar(value="₹0")
        
        def create_stat(parent, title, var, color):
            card = tk.Frame(parent, bg=self.colors['card_bg'], relief='raised', bd=2)
            card.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=8)
            tk.Label(card, text=title, font=self.fonts['heading'],
                    bg=self.colors['card_bg']).pack(pady=(10, 5))
            tk.Label(card, textvariable=var, font=('Arial', 20, 'bold'),
                    bg=self.colors['card_bg'], fg=color).pack(pady=(0, 10))
        
        create_stat(stats_frame, "Attendance", attendance_var, self.colors['success'])
        create_stat(stats_frame, "Stock In", stock_in_var, self.colors['info'])
        create_stat(stats_frame, "Stock Out", stock_out_var, self.colors['warning'])
        create_stat(stats_frame, "Cash", cash_var, self.colors['primary'])
        
        # Details table
        table_frame = tk.Frame(parent, bg=self.colors['card_bg'])
        table_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        columns = ('Time', 'Activity', 'Details', 'By')
        daily_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=12)
        
        for col in columns:
            daily_tree.heading(col, text=col)
            width = 100 if col == 'Time' else (150 if col == 'Activity' else 200)
            daily_tree.column(col, width=width)
        
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=daily_tree.yview)
        daily_tree.configure(yscrollcommand=scrollbar.set)
        
        daily_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        def generate_daily_report():
            for item in daily_tree.get_children():
                daily_tree.delete(item)
            
            selected_date = daily_date.get_date().strftime('%Y-%m-%d')
            
            con = self.get_db()
            
            # Get stats
            att_count = con.execute("""
                SELECT COUNT(*) FROM attendance WHERE date = ? AND status = 'Present'
            """, (selected_date,)).fetchone()[0]
            
            stock_in = con.execute("""
                SELECT COUNT(*) FROM stock_transactions 
                WHERE DATE(created_at) = ? AND transaction_type = 'IN'
            """, (selected_date,)).fetchone()[0]
            
            stock_out = con.execute("""
                SELECT COUNT(*) FROM stock_transactions 
                WHERE DATE(created_at) = ? AND transaction_type = 'OUT'
            """, (selected_date,)).fetchone()[0]
            
            cash_total = con.execute("""
                SELECT COALESCE(SUM(amount), 0) FROM cash_transactions 
                WHERE date = ?
            """, (selected_date,)).fetchone()[0]
            
            attendance_var.set(str(att_count))
            stock_in_var.set(str(stock_in))
            stock_out_var.set(str(stock_out))
            cash_var.set(f"₹{cash_total:,.2f}")
            
            # Load activities
            activities = []
            
            # Attendance
            att_records = con.execute("""
                SELECT a.*, e.name FROM attendance a
                JOIN employees e ON a.emp_id = e.emp_id
                WHERE a.date = ?
            """, (selected_date,)).fetchall()
            for rec in att_records:
                activities.append((
                    rec['check_in_time'] or rec['marked_at'][:5],
                    'Attendance',
                    f"{rec['name']} - {rec['status']}",
                    rec['marked_by'] or 'System'
                ))
            
            # Stock transactions
            stock_trans = con.execute("""
                SELECT st.*, p.name FROM stock_transactions st
                JOIN products p ON st.product_id = p.product_id
                WHERE DATE(st.created_at) = ?
            """, (selected_date,)).fetchall()
            for trans in stock_trans:
                activities.append((
                    trans['created_at'][11:16],
                    f"Stock {trans['transaction_type']}",
                    f"{trans['name']} - Qty: {trans['quantity']}",
                    trans['created_by'] or 'System'
                ))
            
            # Sort by time
            activities.sort(key=lambda x: x[0])
            
            for activity in activities:
                daily_tree.insert('', tk.END, values=activity)
            
            con.close()
        
        def export_daily():
            selected_date = daily_date.get_date().strftime('%Y-%m-%d')
            
            data = {
                'Attendance': [attendance_var.get()],
                'Stock In': [stock_in_var.get()],
                'Stock Out': [stock_out_var.get()],
                'Cash': [cash_var.get()]
            }
            
            df = pd.DataFrame(data)
            
            file_path = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel files", "*.xlsx")],
                initialfile=f"Daily_Report_{selected_date}.xlsx"
            )
            
            if file_path:
                df.to_excel(file_path, index=False)
                messagebox.showinfo("Success", f"Report exported to:\n{file_path}")
        
        btn_frame = tk.Frame(controls, bg=self.colors['bg'])
        btn_frame.pack(side=tk.RIGHT)
        
        tk.Button(btn_frame, text="🔄 Generate", command=generate_daily_report,
                 bg=self.colors['info'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.LEFT, padx=5)
        
        tk.Button(btn_frame, text="⬇️ Export", command=export_daily,
                 bg=self.colors['accent'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.LEFT, padx=5)
        
        generate_daily_report()
    
    def setup_weekly_report(self, parent):
        """Setup weekly report UI."""
        controls = tk.Frame(parent, bg=self.colors['bg'])
        controls.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(controls, text="Weekly Activity Report", font=self.fonts['subtitle'],
                bg=self.colors['bg'], fg=self.colors['primary']).pack(side=tk.LEFT)
        
        tk.Label(controls, text="Week Starting:", font=self.fonts['bold'],
                bg=self.colors['bg']).pack(side=tk.LEFT, padx=(20, 5))
        
        weekly_date = DateEntry(controls, width=12, background=self.colors['primary'],
                               foreground='white', borderwidth=2)
        weekly_date.pack(side=tk.LEFT, padx=5)
        
        # Chart area
        chart_frame = tk.Frame(parent, bg=self.colors['card_bg'], relief='raised', bd=2)
        chart_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        def generate_weekly_report():
            for widget in chart_frame.winfo_children():
                widget.destroy()
            
            start_date = weekly_date.get_date()
            dates = [(start_date + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(7)]
            
            con = self.get_db()
            
            attendance_data = []
            stock_data = []
            
            for dt in dates:
                att = con.execute("""
                    SELECT COUNT(*) FROM attendance WHERE date = ? AND status = 'Present'
                """, (dt,)).fetchone()[0]
                attendance_data.append(att)
                
                stock = con.execute("""
                    SELECT COUNT(*) FROM stock_transactions WHERE DATE(created_at) = ?
                """, (dt,)).fetchone()[0]
                stock_data.append(stock)
            
            con.close()
            
            # Create chart
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
            
            days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
            
            ax1.bar(days, attendance_data, color=self.colors['success'])
            ax1.set_title('Weekly Attendance', fontsize=14, fontweight='bold')
            ax1.set_ylabel('Employees Present')
            
            ax2.bar(days, stock_data, color=self.colors['info'])
            ax2.set_title('Weekly Stock Transactions', fontsize=14, fontweight='bold')
            ax2.set_ylabel('Transactions')
            
            plt.tight_layout()
            
            canvas = FigureCanvasTkAgg(fig, master=chart_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        def export_weekly():
            start_date = weekly_date.get_date()
            dates = [(start_date + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(7)]
            
            con = self.get_db()
            
            data = []
            for dt in dates:
                att = con.execute("""
                    SELECT COUNT(*) FROM attendance WHERE date = ? AND status = 'Present'
                """, (dt,)).fetchone()[0]
                
                stock_in = con.execute("""
                    SELECT COUNT(*) FROM stock_transactions 
                    WHERE DATE(created_at) = ? AND transaction_type = 'IN'
                """, (dt,)).fetchone()[0]
                
                stock_out = con.execute("""
                    SELECT COUNT(*) FROM stock_transactions 
                    WHERE DATE(created_at) = ? AND transaction_type = 'OUT'
                """, (dt,)).fetchone()[0]
                
                data.append({
                    'Date': dt,
                    'Attendance': att,
                    'Stock In': stock_in,
                    'Stock Out': stock_out
                })
            
            con.close()
            
            df = pd.DataFrame(data)
            
            file_path = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel files", "*.xlsx")],
                initialfile=f"Weekly_Report_{start_date.strftime('%Y-%m-%d')}.xlsx"
            )
            
            if file_path:
                df.to_excel(file_path, index=False)
                messagebox.showinfo("Success", f"Report exported to:\n{file_path}")
        
        btn_frame = tk.Frame(controls, bg=self.colors['bg'])
        btn_frame.pack(side=tk.RIGHT)
        
        tk.Button(btn_frame, text="🔄 Generate", command=generate_weekly_report,
                 bg=self.colors['info'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.LEFT, padx=5)
        
        tk.Button(btn_frame, text="⬇️ Export", command=export_weekly,
                 bg=self.colors['accent'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.LEFT, padx=5)
        
        generate_weekly_report()
    
    def setup_monthly_report(self, parent):
        """Setup monthly report UI."""
        controls = tk.Frame(parent, bg=self.colors['bg'])
        controls.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(controls, text="Monthly Activity Report", font=self.fonts['subtitle'],
                bg=self.colors['bg'], fg=self.colors['primary']).pack(side=tk.LEFT)
        
        tk.Label(controls, text="Month:", font=self.fonts['bold'],
                bg=self.colors['bg']).pack(side=tk.LEFT, padx=(20, 5))
        
        months = ['January', 'February', 'March', 'April', 'May', 'June',
                 'July', 'August', 'September', 'October', 'November', 'December']
        month_var = tk.StringVar(value=datetime.now().strftime('%B'))
        month_combo = ttk.Combobox(controls, textvariable=month_var, values=months,
                                  width=12, state='readonly')
        month_combo.pack(side=tk.LEFT, padx=5)
        
        tk.Label(controls, text="Year:", font=self.fonts['bold'],
                bg=self.colors['bg']).pack(side=tk.LEFT, padx=(10, 5))
        
        year_var = tk.IntVar(value=datetime.now().year)
        year_spin = tk.Spinbox(controls, from_=2020, to=2030, textvariable=year_var,
                              width=6, font=self.fonts['normal'])
        year_spin.pack(side=tk.LEFT, padx=5)
        
        # Summary cards
        summary_frame = tk.Frame(parent, bg=self.colors['bg'])
        summary_frame.pack(fill=tk.X, pady=15)
        
        total_att_var = tk.StringVar(value="0")
        avg_att_var = tk.StringVar(value="0%")
        stock_trans_var = tk.StringVar(value="0")
        salary_paid_var = tk.StringVar(value="₹0")
        
        def create_monthly_stat(parent, title, var, color):
            card = tk.Frame(parent, bg=self.colors['card_bg'], relief='raised', bd=2)
            card.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=8)
            tk.Label(card, text=title, font=self.fonts['heading'],
                    bg=self.colors['card_bg']).pack(pady=(15, 5))
            tk.Label(card, textvariable=var, font=('Arial', 22, 'bold'),
                    bg=self.colors['card_bg'], fg=color).pack(pady=(0, 15))
        
        create_monthly_stat(summary_frame, "Total Attendance", total_att_var, self.colors['success'])
        create_monthly_stat(summary_frame, "Avg. Attendance", avg_att_var, self.colors['info'])
        create_monthly_stat(summary_frame, "Stock Transactions", stock_trans_var, self.colors['warning'])
        create_monthly_stat(summary_frame, "Salary Paid", salary_paid_var, self.colors['primary'])
        
        # Details area
        details_frame = tk.Frame(parent, bg=self.colors['card_bg'], relief='raised', bd=2)
        details_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        details_text = scrolledtext.ScrolledText(details_frame, height=15,
                                                font=self.fonts['normal'],
                                                bg=self.colors['bg'], wrap=tk.WORD)
        details_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        def generate_monthly_report():
            details_text.delete('1.0', tk.END)
            
            month = months.index(month_var.get()) + 1
            year = year_var.get()
            
            start_date = date(year, month, 1)
            end_date = start_date + relativedelta(months=1, days=-1)
            
            con = self.get_db()
            
            # Attendance stats
            total_att = con.execute("""
                SELECT COUNT(*) FROM attendance 
                WHERE date BETWEEN ? AND ? AND status = 'Present'
            """, (start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))).fetchone()[0]
            
            working_days = con.execute("""
                SELECT COUNT(DISTINCT date) FROM attendance 
                WHERE date BETWEEN ? AND ?
            """, (start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))).fetchone()[0]
            
            total_emp = con.execute("SELECT COUNT(*) FROM employees WHERE is_active = 1").fetchone()[0]
            
            avg_att = (total_att / (working_days * total_emp) * 100) if working_days > 0 and total_emp > 0 else 0
            
            # Stock transactions
            stock_trans = con.execute("""
                SELECT COUNT(*) FROM stock_transactions 
                WHERE DATE(created_at) BETWEEN ? AND ?
            """, (start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))).fetchone()[0]
            
            # Salary paid
            salary_total = con.execute("""
                SELECT COALESCE(SUM(amount_paid), 0) FROM salary_payments 
                WHERE month = ? AND year = ?
            """, (month_var.get(), year)).fetchone()[0]
            
            total_att_var.set(str(total_att))
            avg_att_var.set(f"{avg_att:.1f}%")
            stock_trans_var.set(str(stock_trans))
            salary_paid_var.set(f"₹{salary_total:,.2f}")
            
            # Generate detailed report
            details_text.insert(tk.END, f"📊 MONTHLY REPORT - {month_var.get()} {year}\n", 'header')
            details_text.insert(tk.END, "=" * 70 + "\n\n")
            
            details_text.insert(tk.END, "📋 ATTENDANCE SUMMARY\n", 'subheader')
            details_text.insert(tk.END, f"Total Present: {total_att}\n")
            details_text.insert(tk.END, f"Working Days: {working_days}\n")
            details_text.insert(tk.END, f"Average Attendance: {avg_att:.1f}%\n\n")
            
            details_text.insert(tk.END, "📦 STOCK SUMMARY\n", 'subheader')
            details_text.insert(tk.END, f"Total Transactions: {stock_trans}\n")
            
            stock_in = con.execute("""
                SELECT COALESCE(SUM(quantity), 0) FROM stock_transactions 
                WHERE DATE(created_at) BETWEEN ? AND ? AND transaction_type = 'IN'
            """, (start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))).fetchone()[0]
            
            stock_out = con.execute("""
                SELECT COALESCE(SUM(quantity), 0) FROM stock_transactions 
                WHERE DATE(created_at) BETWEEN ? AND ? AND transaction_type = 'OUT'
            """, (start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))).fetchone()[0]
            
            details_text.insert(tk.END, f"Stock In: {stock_in} units\n")
            details_text.insert(tk.END, f"Stock Out: {stock_out} units\n\n")
            
            details_text.insert(tk.END, "💰 SALARY SUMMARY\n", 'subheader')
            details_text.insert(tk.END, f"Total Paid: ₹{salary_total:,.2f}\n")
            
            salary_records = con.execute("""
                SELECT e.name, sp.amount_paid 
                FROM salary_payments sp
                JOIN employees e ON sp.emp_id = e.emp_id
                WHERE sp.month = ? AND sp.year = ?
            """, (month_var.get(), year)).fetchall()
            
            for rec in salary_records:
                details_text.insert(tk.END, f"  • {rec['name']}: ₹{rec['amount_paid']:,.2f}\n")
            
            con.close()
        
        def export_monthly():
            month = months.index(month_var.get()) + 1
            year = year_var.get()
            
            data = {
                'Metric': ['Total Attendance', 'Avg. Attendance', 'Stock Transactions', 'Salary Paid'],
                'Value': [total_att_var.get(), avg_att_var.get(), stock_trans_var.get(), salary_paid_var.get()]
            }
            
            df = pd.DataFrame(data)
            
            file_path = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel files", "*.xlsx")],
                initialfile=f"Monthly_Report_{year}-{month:02d}.xlsx"
            )
            
            if file_path:
                df.to_excel(file_path, index=False)
                messagebox.showinfo("Success", f"Report exported to:\n{file_path}")
        
        btn_frame = tk.Frame(controls, bg=self.colors['bg'])
        btn_frame.pack(side=tk.RIGHT)
        
        tk.Button(btn_frame, text="🔄 Generate", command=generate_monthly_report,
                 bg=self.colors['info'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.LEFT, padx=5)
        
        tk.Button(btn_frame, text="⬇️ Export", command=export_monthly,
                 bg=self.colors['accent'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.LEFT, padx=5)
        
        generate_monthly_report()
    
    def setup_employees_tab(self):
        """Setup employee management tab (Admin only)."""
        emp_tab = tk.Frame(self.notebook, bg=self.colors['bg'], padx=20, pady=20)
        self.notebook.add(emp_tab, text="👥 Employees")
        
        controls = tk.Frame(emp_tab, bg=self.colors['bg'])
        controls.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(controls, text="Employee Management", font=self.fonts['subtitle'],
                bg=self.colors['bg'], fg=self.colors['primary']).pack(side=tk.LEFT)
        
        tk.Button(controls, text="➕ Add Employee", command=self.add_employee_dialog,
                 bg=self.colors['accent'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(controls, text="✏️ Edit", command=self.edit_employee,
                 bg=self.colors['info'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(controls, text="🗑️ Remove", command=self.remove_employee,
                 bg=self.colors['admin'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.RIGHT, padx=5)
        
        # Employees table
        table_frame = tk.Frame(emp_tab, bg=self.colors['card_bg'])
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        columns = ('ID', 'Emp ID', 'Name', 'Phone', 'Position', 'Salary', 'Salary Date', 'Joined')
        self.emp_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=15)
        
        for col in columns:
            self.emp_tree.heading(col, text=col)
            if col in ['ID', 'Salary Date']:
                width = 60
            elif col == 'Emp ID':
                width = 100
            elif col == 'Name':
                width = 180
            else:
                width = 120
            self.emp_tree.column(col, width=width)
        
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.emp_tree.yview)
        self.emp_tree.configure(yscrollcommand=scrollbar.set)
        
        self.emp_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.refresh_employees_table()
    
    def refresh_employees_table(self):
        """Refresh employees table."""
        for item in self.emp_tree.get_children():
            self.emp_tree.delete(item)
        
        con = self.get_db()
        employees = con.execute("""
            SELECT * FROM employees WHERE is_active = 1 ORDER BY name
        """).fetchall()
        con.close()
        
        for emp in employees:
            self.emp_tree.insert('', tk.END, values=(
                emp['id'],
                emp['emp_id'],
                emp['name'],
                emp['phone'],
                emp['position'] or 'N/A',
                f"₹{emp['salary']:,.2f}",
                emp['salary_date'],
                emp['joined_date']
            ))
    
    def add_employee_dialog(self):
        """Dialog to add new employee."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Add New Employee")
        dialog.geometry("500x600")
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="Add New Employee", font=self.fonts['subtitle']).pack(pady=15)
        
        frame = tk.Frame(dialog)
        frame.pack(padx=30, pady=20, fill=tk.BOTH, expand=True)
        
        fields = [
            ("Employee ID:*", "emp_id"),
            ("Name:*", "name"),
            ("Phone:*", "phone"),
            ("Email:", "email"),
            ("Position:", "position"),
            ("Monthly Salary:*", "salary"),
            ("Salary Date (1-31):", "salary_date"),
        ]
        
        entries = {}
        for i, (label, key) in enumerate(fields):
            tk.Label(frame, text=label, font=self.fonts['bold']).grid(row=i, column=0,
                                                                       sticky='w', pady=8)
            entries[key] = tk.Entry(frame, width=30, font=self.fonts['normal'])
            entries[key].grid(row=i, column=1, pady=8, padx=10)
        
        entries['salary_date'].insert(0, '1')
        entries['salary'].insert(0, '0')
        
        def save_employee():
            try:
                emp_id = entries['emp_id'].get().strip()
                name = entries['name'].get().strip()
                phone = entries['phone'].get().strip()
                salary = float(entries['salary'].get())
                salary_date = int(entries['salary_date'].get())
                
                if not all([emp_id, name, phone]):
                    messagebox.showerror("Error", "Please fill all required fields!")
                    return
                
                if salary_date < 1 or salary_date > 31:
                    messagebox.showerror("Error", "Salary date must be between 1 and 31!")
                    return
                
                con = self.get_db()
                con.execute("""
                    INSERT INTO employees (emp_id, name, phone, email, position, salary, salary_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    emp_id, name, phone,
                    entries['email'].get().strip() or None,
                    entries['position'].get().strip() or None,
                    salary, salary_date
                ))
                con.commit()
                con.close()
                
                messagebox.showinfo("Success", "Employee added successfully!")
                self.refresh_employees_table()
                self.refresh_dashboard()
                dialog.destroy()
            except ValueError:
                messagebox.showerror("Error", "Invalid numeric values!")
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Employee ID already exists!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to add employee: {str(e)}")
        
        tk.Button(dialog, text="💾 Add Employee", command=save_employee,
                 bg=self.colors['accent'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=30, pady=12).pack(pady=20)
    
    def edit_employee(self):
        """Edit selected employee."""
        selection = self.emp_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select an employee to edit!")
            return
        
        item = self.emp_tree.item(selection[0])
        emp_id = item['values'][0]
        
        con = self.get_db()
        employee = con.execute("SELECT * FROM employees WHERE id = ?", (emp_id,)).fetchone()
        con.close()
        
        dialog = tk.Toplevel(self.root)
        dialog.title("Edit Employee")
        dialog.geometry("500x600")
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="Edit Employee", font=self.fonts['subtitle']).pack(pady=15)
        
        frame = tk.Frame(dialog)
        frame.pack(padx=30, pady=20, fill=tk.BOTH, expand=True)
        
        fields = [
            ("Employee ID:", "emp_id", employee['emp_id'], False),
            ("Name:*", "name", employee['name'], True),
            ("Phone:*", "phone", employee['phone'], True),
            ("Email:", "email", employee['email'], True),
            ("Position:", "position", employee['position'], True),
            ("Monthly Salary:*", "salary", employee['salary'], True),
            ("Salary Date:", "salary_date", employee['salary_date'], True),
        ]
        
        entries = {}
        for i, (label, key, value, editable) in enumerate(fields):
            tk.Label(frame, text=label, font=self.fonts['bold']).grid(row=i, column=0,
                                                                       sticky='w', pady=8)
            entries[key] = tk.Entry(frame, width=30, font=self.fonts['normal'])
            entries[key].grid(row=i, column=1, pady=8, padx=10)
            if value:
                entries[key].insert(0, str(value))
            if not editable:
                entries[key].config(state='readonly')
        
        def update_employee():
            try:
                name = entries['name'].get().strip()
                phone = entries['phone'].get().strip()
                salary = float(entries['salary'].get())
                salary_date = int(entries['salary_date'].get())
                
                if not all([name, phone]):
                    messagebox.showerror("Error", "Name and Phone are required!")
                    return
                
                con_update = self.get_db()
                con_update.execute("""
                    UPDATE employees SET 
                    name = ?, phone = ?, email = ?, position = ?, salary = ?, salary_date = ?
                    WHERE id = ?
                """, (
                    name, phone,
                    entries['email'].get().strip() or None,
                    entries['position'].get().strip() or None,
                    salary, salary_date, emp_id
                ))
                con_update.commit()
                con_update.close()
                
                messagebox.showinfo("Success", "Employee updated successfully!")
                self.refresh_employees_table()
                dialog.destroy()
            except ValueError:
                messagebox.showerror("Error", "Invalid numeric values!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update employee: {str(e)}")
        
        tk.Button(dialog, text="💾 Update Employee", command=update_employee,
                 bg=self.colors['info'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=30, pady=12).pack(pady=20)
    
    def remove_employee(self):
        """Remove (deactivate) selected employee."""
        selection = self.emp_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select an employee to remove!")
            return
        
        item = self.emp_tree.item(selection[0])
        emp_id = item['values'][0]
        emp_name = item['values'][2]
        
        if messagebox.askyesno("Confirm", f"Remove employee '{emp_name}'?"):
            try:
                con = self.get_db()
                con.execute("UPDATE employees SET is_active = 0 WHERE id = ?", (emp_id,))
                con.commit()
                con.close()
                
                messagebox.showinfo("Success", "Employee removed successfully!")
                self.refresh_employees_table()
                self.refresh_dashboard()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to remove employee: {str(e)}")
    
    def setup_users_tab(self):
        """Setup user management tab (Admin only)."""
        users_tab = tk.Frame(self.notebook, bg=self.colors['bg'], padx=20, pady=20)
        self.notebook.add(users_tab, text="🔐 Users")
        
        controls = tk.Frame(users_tab, bg=self.colors['bg'])
        controls.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(controls, text="User Management", font=self.fonts['subtitle'],
                bg=self.colors['bg'], fg=self.colors['primary']).pack(side=tk.LEFT)
        
        tk.Button(controls, text="➕ Add User", command=self.add_user_dialog,
                 bg=self.colors['accent'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.RIGHT, padx=5)
        
        tk.Button(controls, text="🔄 Reset Password", command=self.reset_user_password,
                 bg=self.colors['warning'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.RIGHT, padx=5)
        
        # Users table
        table_frame = tk.Frame(users_tab, bg=self.colors['card_bg'])
        table_frame.pack(fill=tk.BOTH, expand=True)

        columns = ('ID', 'Username', 'Full Name', 'Role', 'Created At', 'Status')
        self.users_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=15)

        col_widths = {'ID': 50, 'Username': 130, 'Full Name': 180,
                      'Role': 100, 'Created At': 170, 'Status': 80}
        for col in columns:
            self.users_tree.heading(col, text=col)
            self.users_tree.column(col, width=col_widths.get(col, 120))

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.users_tree.yview)
        self.users_tree.configure(yscrollcommand=scrollbar.set)

        self.users_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        tk.Button(controls, text="🚫 Toggle Active", command=self.toggle_user_active,
                 bg=self.colors['admin'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=15).pack(side=tk.RIGHT, padx=5)

        self.refresh_users_table()

    # ─────────────────────────────────────────────────────────────────────────
    #  USER MANAGEMENT HELPERS
    # ─────────────────────────────────────────────────────────────────────────

    def refresh_users_table(self):
        """Refresh users table."""
        for item in self.users_tree.get_children():
            self.users_tree.delete(item)

        con = self.get_db()
        users = con.execute("SELECT * FROM users ORDER BY role, username").fetchall()
        con.close()

        role_icons = {'admin': '👑', 'manager': '🔑', 'user': '👤'}
        for u in users:
            icon = role_icons.get(u['role'], '👤')
            status = '✅ Active' if u['is_active'] else '❌ Inactive'
            self.users_tree.insert('', tk.END, values=(
                u['id'],
                u['username'],
                u['full_name'],
                f"{icon} {u['role'].title()}",
                u['created_at'],
                status
            ))

    def add_user_dialog(self):
        """Dialog to add a new system user."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Add New User")
        dialog.geometry("460x480")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.configure(bg='white')

        tk.Label(dialog, text="🔐 Add New User", font=self.fonts['subtitle'],
                bg='white', fg=self.colors['primary']).pack(pady=20)

        frame = tk.Frame(dialog, bg='white')
        frame.pack(padx=40, pady=10, fill=tk.BOTH, expand=True)

        fields = [
            ("Username:*", "username"),
            ("Full Name:*", "full_name"),
            ("Password:*", "password"),
            ("Confirm Password:*", "confirm"),
        ]
        entries = {}
        for i, (label, key) in enumerate(fields):
            tk.Label(frame, text=label, font=self.fonts['bold'], bg='white',
                    anchor='w').grid(row=i, column=0, sticky='w', pady=8)
            show = '●' if 'assword' in label else ''
            e = tk.Entry(frame, width=28, font=self.fonts['normal'], show=show)
            e.grid(row=i, column=1, pady=8, padx=10)
            entries[key] = e

        tk.Label(frame, text="Role:*", font=self.fonts['bold'],
                bg='white', anchor='w').grid(row=4, column=0, sticky='w', pady=8)
        role_var = tk.StringVar(value='user')
        role_combo = ttk.Combobox(frame, textvariable=role_var,
                                  values=['admin', 'manager', 'user'],
                                  width=26, state='readonly')
        role_combo.grid(row=4, column=1, pady=8, padx=10)

        def save_user():
            username  = entries['username'].get().strip()
            full_name = entries['full_name'].get().strip()
            password  = entries['password'].get()
            confirm   = entries['confirm'].get()
            role      = role_var.get()

            if not all([username, full_name, password]):
                messagebox.showerror("Error", "All fields are required!", parent=dialog)
                return
            if password != confirm:
                messagebox.showerror("Error", "Passwords do not match!", parent=dialog)
                return
            if len(password) < 6:
                messagebox.showerror("Error", "Password must be at least 6 characters!", parent=dialog)
                return

            pw_hash = hashlib.sha256(password.encode()).hexdigest()
            try:
                con = self.get_db()
                con.execute("""
                    INSERT INTO users (username, password_hash, role, full_name)
                    VALUES (?, ?, ?, ?)
                """, (username, pw_hash, role, full_name))
                con.commit()
                con.close()
                messagebox.showinfo("Success", f"User '{username}' created successfully!")
                self.refresh_users_table()
                dialog.destroy()
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", "Username already exists!", parent=dialog)
            except Exception as e:
                messagebox.showerror("Error", str(e), parent=dialog)

        tk.Button(dialog, text="💾 Create User", command=save_user,
                 bg=self.colors['accent'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=30, pady=12).pack(pady=25)

    def reset_user_password(self):
        """Reset password for selected user."""
        selection = self.users_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a user first!")
            return

        item     = self.users_tree.item(selection[0])
        user_id  = item['values'][0]
        username = item['values'][1]

        dialog = tk.Toplevel(self.root)
        dialog.title("Reset Password")
        dialog.geometry("400x300")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.configure(bg='white')

        tk.Label(dialog, text=f"Reset Password\n{username}",
                font=self.fonts['subtitle'], bg='white',
                fg=self.colors['primary']).pack(pady=20)

        frame = tk.Frame(dialog, bg='white')
        frame.pack(padx=30)

        tk.Label(frame, text="New Password:*", font=self.fonts['bold'],
                bg='white').grid(row=0, column=0, sticky='w', pady=10)
        new_pw_entry = tk.Entry(frame, width=25, font=self.fonts['normal'], show='●')
        new_pw_entry.grid(row=0, column=1, pady=10, padx=10)

        tk.Label(frame, text="Confirm:*", font=self.fonts['bold'],
                bg='white').grid(row=1, column=0, sticky='w', pady=10)
        confirm_entry = tk.Entry(frame, width=25, font=self.fonts['normal'], show='●')
        confirm_entry.grid(row=1, column=1, pady=10, padx=10)

        def do_reset():
            new_pw  = new_pw_entry.get()
            confirm = confirm_entry.get()
            if not new_pw:
                messagebox.showerror("Error", "Password cannot be empty!", parent=dialog)
                return
            if new_pw != confirm:
                messagebox.showerror("Error", "Passwords do not match!", parent=dialog)
                return
            if len(new_pw) < 6:
                messagebox.showerror("Error", "Password must be at least 6 characters!", parent=dialog)
                return

            pw_hash = hashlib.sha256(new_pw.encode()).hexdigest()
            con = self.get_db()
            con.execute("UPDATE users SET password_hash = ? WHERE id = ?", (pw_hash, user_id))
            con.commit()
            con.close()
            messagebox.showinfo("Success", f"Password reset for '{username}'!")
            dialog.destroy()

        tk.Button(dialog, text="🔄 Reset Password", command=do_reset,
                 bg=self.colors['warning'], fg='white', font=self.fonts['bold'],
                 relief='flat', cursor='hand2', padx=25, pady=10).pack(pady=20)

    def toggle_user_active(self):
        """Toggle active/inactive status of selected user."""
        selection = self.users_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a user!")
            return

        item     = self.users_tree.item(selection[0])
        user_id  = item['values'][0]
        username = item['values'][1]
        status   = item['values'][5]

        new_status = 0 if 'Active' in status else 1
        action     = "deactivate" if new_status == 0 else "activate"

        if messagebox.askyesno("Confirm", f"Are you sure you want to {action} user '{username}'?"):
            con = self.get_db()
            con.execute("UPDATE users SET is_active = ? WHERE id = ?", (new_status, user_id))
            con.commit()
            con.close()
            messagebox.showinfo("Success", f"User '{username}' {action}d!")
            self.refresh_users_table()


# ═══════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    root = tk.Tk()
    app  = MobileShopApp(root)
    root.mainloop()

