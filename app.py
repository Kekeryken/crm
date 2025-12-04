import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import pandas as pd

class ClientApp:
    def __init__(self, root):
        # Инициализация БД и интерфейса
        self.root = root
        self.root.title("Клиентская база")
        self.conn = sqlite3.connect('clients.db')
        self.cursor = self.conn.cursor()
        self.init_db()  # Создание таблиц
        self.STATUSES = ['Новый', 'В обработке', 'Выполнен', 'Отменен']
        self.setup_ui()  # Настройка интерфейса
        self.refresh_clients()  # Загрузка данных

    # ========== БАЗА ДАННЫХ ==========
    def init_db(self):
        """Создание таблиц clients и orders если их нет"""
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY,
                full_name TEXT NOT NULL,
                contact TEXT,
                reg_date TEXT,
                notes TEXT
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY,
                client_id INTEGER,
                order_date TEXT,
                description TEXT,
                amount REAL,
                status TEXT DEFAULT 'Новый',
                FOREIGN KEY (client_id) REFERENCES clients (id)
            )
        ''')
        self.conn.commit()

    # ========== ИНТЕРФЕЙС ==========
    def setup_ui(self):
        """Создание всех элементов интерфейса"""
        # Панель кнопок управления
        buttons = [
            ('➕ Добавить', self.add_client),
            ('✏️ Изменить', self.edit_client),
            ('🗑️ Удалить', self.delete_client),
            ('📋 Заказы', self.show_orders),
            ('📊 Отчет', self.show_report),
            ('📤 Экспорт', self.export_data),
            ('📥 Импорт', self.import_data)
        ]
        for i, (text, cmd) in enumerate(buttons):
            ttk.Button(self.root, text=text, command=cmd).grid(row=0, column=i, padx=2, pady=5)

        # Поле поиска
        ttk.Label(self.root, text="🔍 Поиск:").grid(row=1, column=0, padx=5)
        self.search_box = ttk.Entry(self.root, width=30)
        self.search_box.grid(row=1, column=1, columnspan=3, padx=5)
        ttk.Button(self.root, text="Найти", command=self.search).grid(row=1, column=4, padx=5)
        ttk.Button(self.root, text="Сброс", command=self.refresh_clients).grid(row=1, column=5, padx=5)

        # Таблица клиентов
        cols = ("ID", "ФИО", "Контакты", "Дата", "Заметки")
        self.table = ttk.Treeview(self.root, columns=cols, show="headings", height=15)
        for col in cols:
            self.table.heading(col, text=col)
            self.table.column(col, width=120)
        self.table.grid(row=2, column=0, columnspan=7, padx=5, pady=5, sticky="nsew")

        # Полоса прокрутки
        scrollbar = ttk.Scrollbar(self.root, orient=tk.VERTICAL, command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        scrollbar.grid(row=2, column=7, sticky="ns")

        # Настройка растягивания
        self.root.grid_columnconfigure(6, weight=1)
        self.root.grid_rowconfigure(2, weight=1)

    # ========== ОСНОВНЫЕ ФУНКЦИИ ==========
    def refresh_clients(self, search_term=""):
        """Загрузка клиентов в таблицу (с поиском если указан term)"""
        self.table.delete(*self.table.get_children())
        if search_term:
            self.cursor.execute("SELECT * FROM clients WHERE full_name LIKE ? OR contact LIKE ? ORDER BY full_name",
                               (f'%{search_term}%', f'%{search_term}%'))
        else:
            self.cursor.execute("SELECT * FROM clients ORDER BY full_name")
        for row in self.cursor.fetchall():
            self.table.insert("", tk.END, values=row)

    def add_client(self):
        """Открытие формы добавления клиента"""
        self.client_form("Добавить клиента")

    def edit_client(self):
        """Открытие формы редактирования выбранного клиента"""
        if selected := self.table.selection():
            self.client_form("Изменить клиента", self.table.item(selected[0])['values'])
        else:
            messagebox.showwarning("Ошибка", "Выберите клиента")

    def client_form(self, title, data=None):
        """Универсальная форма для добавления/редактирования клиента"""
        win = tk.Toplevel(self.root)
        win.title(title)
        
        fields = ["ФИО", "Контакты", "Дата регистрации", "Примечания"]
        entries = []
        
        for i, field in enumerate(fields):
            ttk.Label(win, text=field + ":").grid(row=i, column=0, padx=5, pady=5)
            entry = ttk.Entry(win, width=30)
            entry.grid(row=i, column=1, padx=5, pady=5)
            if data and i+1 < len(data):
                entry.insert(0, data[i+1])
            entries.append(entry)

        def save():
            """Сохранение клиента в БД"""
            if not (name := entries[0].get().strip()):
                messagebox.showerror("Ошибка", "Введите ФИО")
                return
            try:
                if data:  # Редактирование
                    self.cursor.execute('UPDATE clients SET full_name=?, contact=?, reg_date=?, notes=? WHERE id=?',
                                      (name, entries[1].get(), entries[2].get() or datetime.now().strftime("%Y-%m-%d"),
                                       entries[3].get(), data[0]))
                else:  # Добавление
                    self.cursor.execute('INSERT INTO clients (full_name, contact, reg_date, notes) VALUES (?, ?, ?, ?)',
                                      (name, entries[1].get(), entries[2].get() or datetime.now().strftime("%Y-%m-%d"),
                                       entries[3].get()))
                self.conn.commit()
                self.refresh_clients()
                win.destroy()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

        ttk.Button(win, text="💾 Сохранить", command=save).grid(row=len(fields), column=1, pady=10)

    def delete_client(self):
        """Удаление выбранного клиента (с подтверждением)"""
        if selected := self.table.selection():
            if messagebox.askyesno("Подтверждение", "Удалить клиента и его заказы?"):
                client_id = self.table.item(selected[0])['values'][0]
                self.cursor.execute("DELETE FROM orders WHERE client_id=?", (client_id,))
                self.cursor.execute("DELETE FROM clients WHERE id=?", (client_id,))
                self.conn.commit()
                self.refresh_clients()

    def search(self):
        """Поиск клиентов по ФИО или контактам"""
        self.refresh_clients(self.search_box.get().strip())

    # ========== ЗАКАЗЫ ==========
    def show_orders(self):
        """Отображение заказов выбранного клиента"""
        if not (selected := self.table.selection()):
            messagebox.showwarning("Ошибка", "Выберите клиента")
            return
        
        client_id, client_name = self.table.item(selected[0])['values'][:2]
        win = tk.Toplevel(self.root)
        win.title(f"Заказы: {client_name}")
        
        # Кнопка добавления заказа
        ttk.Button(win, text="➕ Новый заказ", 
                  command=lambda: self.order_form(client_id, client_name)).pack(pady=5)
        
        # Таблица заказов
        cols = ("ID", "Дата", "Описание", "Сумма", "Статус")
        order_table = ttk.Treeview(win, columns=cols, show="headings", height=10)
        for col in cols:
            order_table.heading(col, text=col)
            order_table.column(col, width=100)
        order_table.pack(padx=5, pady=5, fill=tk.BOTH, expand=True)

        def load_orders():
            """Загрузка заказов клиента в таблицу"""
            order_table.delete(*order_table.get_children())
            self.cursor.execute('SELECT id, order_date, description, amount, status FROM orders WHERE client_id=? ORDER BY order_date DESC',
                               (client_id,))
            for row in self.cursor.fetchall():
                order_table.insert("", tk.END, values=row)
        
        load_orders()
        
        # Кнопки управления заказами
        frame = ttk.Frame(win)
        frame.pack(pady=5)
        ttk.Button(frame, text="✏️ Изменить", 
                  command=lambda: self.edit_order(order_table, load_orders)).pack(side=tk.LEFT, padx=2)
        ttk.Button(frame, text="🗑️ Удалить", 
                  command=lambda: self.delete_order(order_table, load_orders)).pack(side=tk.LEFT, padx=2)

    def order_form(self, client_id, client_name, order_data=None):
        """Форма добавления/редактирования заказа"""
        win = tk.Toplevel(self.root)
        win.title("Заказ" + (f" для {client_name}" if not order_data else " (редактирование)"))
        
        # Поля формы
        ttk.Label(win, text="Описание:").grid(row=0, column=0, padx=5, pady=5)
        desc_entry = ttk.Entry(win, width=30)
        desc_entry.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(win, text="Сумма:").grid(row=1, column=0, padx=5, pady=5)
        amount_entry = ttk.Entry(win, width=30)
        amount_entry.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(win, text="Статус:").grid(row=2, column=0, padx=5, pady=5)
        status_combo = ttk.Combobox(win, values=self.STATUSES, width=27, state="readonly")
        status_combo.grid(row=2, column=1, padx=5, pady=5)
        status_combo.set(self.STATUSES[0])
        
        # Заполнение данных при редактировании
        if order_data:
            desc_entry.insert(0, order_data[2])
            amount_entry.insert(0, order_data[3])
            status_combo.set(order_data[4])

        def save():
            """Сохранение заказа в БД"""
            if not (desc := desc_entry.get().strip()):
                messagebox.showerror("Ошибка", "Введите описание")
                return
            try:
                amount = float(amount_entry.get().strip())
                if order_data:  # Редактирование
                    self.cursor.execute('UPDATE orders SET description=?, amount=?, status=? WHERE id=?',
                                      (desc, amount, status_combo.get(), order_data[0]))
                else:  # Добавление
                    self.cursor.execute('INSERT INTO orders (client_id, order_date, description, amount, status) VALUES (?, ?, ?, ?, ?)',
                                      (client_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), desc, amount, status_combo.get()))
                self.conn.commit()
                win.destroy()
                messagebox.showinfo("Успех", "Заказ сохранен")
            except ValueError:
                messagebox.showerror("Ошибка", "Некорректная сумма")
        
        ttk.Button(win, text="💾 Сохранить", command=save).grid(row=3, column=1, pady=10)

    def edit_order(self, table, callback):
        """Редактирование выбранного заказа"""
        if selected := table.selection():
            self.order_form(None, None, table.item(selected[0])['values'])
            callback()  # Обновление таблицы
        else:
            messagebox.showwarning("Ошибка", "Выберите заказ")

    def delete_order(self, table, callback):
        """Удаление выбранного заказа"""
        if selected := table.selection():
            if messagebox.askyesno("Подтверждение", "Удалить заказ?"):
                self.cursor.execute("DELETE FROM orders WHERE id=?", (table.item(selected[0])['values'][0],))
                self.conn.commit()
                callback()  # Обновление таблицы

    # ========== ОТЧЕТЫ ==========
    def show_report(self):
        """Генерация и отображение отчета"""
        win = tk.Toplevel(self.root)
        win.title("📊 Отчет")
        
        text = tk.Text(win, width=80, height=20)
        text.pack(padx=10, pady=10)
        
        # Получение статистики из БД
        self.cursor.execute("SELECT COUNT(*) FROM clients")
        clients_count = self.cursor.fetchone()[0]
        
        self.cursor.execute("SELECT COUNT(*) FROM orders")
        orders_count = self.cursor.fetchone()[0]
        
        self.cursor.execute("SELECT SUM(amount) FROM orders")
        total_amount = self.cursor.fetchone()[0] or 0
        
        self.cursor.execute("SELECT status, COUNT(*), SUM(amount) FROM orders GROUP BY status")
        status_data = self.cursor.fetchall()
        
        # Формирование отчета
        report = f"📋 ОТЧЕТ ПО КЛИЕНТСКОЙ БАЗЕ\n{'='*50}\n\n"
        report += f"👥 Всего клиентов: {clients_count}\n"
        report += f"📦 Всего заказов: {orders_count}\n"
        report += f"💰 Общая сумма: {total_amount:.2f}\n\n"
        report += "📊 Статистика по статусам:\n"
        
        for status, count, amount in status_data:
            report += f"  • {status}: {count} заказ(ов), сумма: {(amount or 0):.2f}\n"
        
        text.insert(1.0, report)
        text.config(state=tk.DISABLED)

    # ========== ЭКСПОРТ/ИМПОРТ ==========
    def export_data(self):
        """Экспорт данных в Excel файл"""
        if path := filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel", "*.xlsx")]):
            try:
                # Экспорт клиентов
                self.cursor.execute("SELECT * FROM clients")
                clients = pd.DataFrame(self.cursor.fetchall(), 
                                     columns=['ID', 'ФИО', 'Контакты', 'Дата', 'Заметки'])
                
                # Экспорт заказов
                self.cursor.execute('''
                    SELECT o.id, c.full_name, o.order_date, o.description, o.amount, o.status
                    FROM orders o JOIN clients c ON o.client_id = c.id
                ''')
                orders = pd.DataFrame(self.cursor.fetchall(), 
                                     columns=['ID', 'Клиент', 'Дата заказа', 'Описание', 'Сумма', 'Статус'])
                
                # Запись в Excel
                with pd.ExcelWriter(path, engine='openpyxl') as writer:
                    clients.to_excel(writer, sheet_name='Клиенты', index=False)
                    orders.to_excel(writer, sheet_name='Заказы', index=False)
                
                messagebox.showinfo("✅ Успех", f"Данные экспортированы:\n{path}")
            except Exception as e:
                messagebox.showerror("❌ Ошибка", f"Ошибка экспорта:\n{str(e)}")

    def import_data(self):
        """Импорт данных из Excel файла"""
        if path := filedialog.askopenfilename(filetypes=[("Excel", "*.xlsx *.xls")]):
            try:
                # Чтение клиентов из Excel
                df = pd.read_excel(path, sheet_name='Клиенты')
                
                for _, row in df.iterrows():
                    # Проверка на существование клиента
                    self.cursor.execute("SELECT id FROM clients WHERE id=?", (row['ID'],))
                    if self.cursor.fetchone():
                        # Обновление существующего
                        self.cursor.execute('UPDATE clients SET full_name=?, contact=?, Дата=?, Заметки=? WHERE id=?',
                                          (row['ФИО'], row['Контакты'], row['Дата'], row['Заметки'], row['ID']))
                    else:
                        # Добавление нового
                        self.cursor.execute('INSERT INTO clients (id, full_name, contact, Дата, Заметки) VALUES (?, ?, ?, ?, ?)',
                                          (row['ID'], row['ФИО'], row['Контакты'], row['Дата'], row['Заметки']))
                
                self.conn.commit()
                self.refresh_clients()
                messagebox.showinfo("✅ Успех", "Данные импортированы")
            except Exception as e:
                messagebox.showerror("❌ Ошибка", f"Ошибка импорта:\n{str(e)}")

# ========== ЗАПУСК ПРОГРАММЫ ==========
if __name__ == "__main__":
    root = tk.Tk()
    app = ClientApp(root)
    root.mainloop()