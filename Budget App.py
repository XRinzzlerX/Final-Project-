##Budget App

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
from datetime import datetime

#database
def init_db():
    """Create the sqlite database and transactions table if they don't exist"""
    conn = sqlite3.connect("budget.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            note TEXT,
            date TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

#transaction function. 
def add_transaction(**kwargs):
    """
    Add a transaction to the database.
 
    Accepted kwargs:
        type     (str)  : "Income" or "Expense"
        category (str)  : e.g. "Food", "Rent", "Salary"
        amount   (float): dollar amount
        note     (str)  : optional description
        date     (str)  : date string, defaults to today
    """
    trans_type = kwargs.get("type", "Expense")
    category   = kwargs.get("category", "General")
    amount     = kwargs.get("amount", 0.0)
    note       = kwargs.get("note", "")
    date       = kwargs.get("date", datetime.now().strftime("%Y-%m-%d"))
 
    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")
 
    conn = sqlite3.connect("budget.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO transactions (type, category, amount, note, date) VALUES (?, ?, ?, ?, ?)",
        (trans_type, category, amount, note, date)
    )
    conn.commit()
    conn.close()
 
 
def get_all_transactions():
    conn = sqlite3.connect("budget.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, date, type, category, amount, note FROM transactions ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows
 
 
def delete_transaction(trans_id):
    conn = sqlite3.connect("budget.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM transactions WHERE id = ?", (trans_id,))
    conn.commit()
    conn.close()
 
 
def get_summary():
    conn = sqlite3.connect("budget.db")
    cursor = conn.cursor()
    cursor.execute("SELECT SUM(amount) FROM transactions WHERE type='Income'")
    income = cursor.fetchone()[0] or 0.0
    cursor.execute("SELECT SUM(amount) FROM transactions WHERE type='Expense'")
    expense = cursor.fetchone()[0] or 0.0
    conn.close()
    return income, expense

#Main app

class BudgetApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("💰 Budget Tracker")
        self.geometry("820x560")
        self.resizable(True, True)
        self.configure(bg="#1a1d2e")
 
        # Color scheme
        self.colors = {
            "bg":        "#1a1d2e",
            "panel":     "#252838",
            "accent":    "#6c63ff",
            "income":    "#43d98c",
            "expense":   "#ff6b6b",
            "text":      "#e8e8f0",
            "subtext":   "#9090aa",
            "border":    "#33364d",
            "entry_bg":  "#1e2133",
        }
 
        init_db()
        self._build_menu()
        self._build_ui()
        self.refresh_table()
        self.refresh_summary()

    #menu bar
    def _build_menu(self):
        menubar = tk.Menu(self, bg=self.colors["panel"], fg=self.colors["text"],
                          activebackground=self.colors["accent"],
                          activeforeground="white", relief="flat")
 
        #file menu
        file_menu = tk.Menu(menubar, tearoff=0, bg=self.colors["panel"],
                            fg=self.colors["text"],
                            activebackground=self.colors["accent"],
                            activeforeground="white")
        file_menu.add_command(label="Clear All Data", command=self.clear_all_data)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.quit)
        menubar.add_cascade(label="File", menu=file_menu)
 
        #add menu
        add_menu = tk.Menu(menubar, tearoff=0, bg=self.colors["panel"],
                           fg=self.colors["text"],
                           activebackground=self.colors["accent"],
                           activeforeground="white")
        add_menu.add_command(label="Add Income",  command=lambda: self.open_add_dialog("Income"))
        add_menu.add_command(label="Add Expense", command=lambda: self.open_add_dialog("Expense"))
        menubar.add_cascade(label="Add", menu=add_menu)
 
        #help menu
        help_menu = tk.Menu(menubar, tearoff=0, bg=self.colors["panel"],
                            fg=self.colors["text"],
                            activebackground=self.colors["accent"],
                            activeforeground="white")
        help_menu.add_command(label="About", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)
 
        self.config(menu=menubar)
    
    
    #main ui
    def _build_ui(self):
        c = self.colors
 
        # Title bar
        title_bar = tk.Frame(self, bg=c["panel"], pady=14)
        title_bar.pack(fill="x")
        tk.Label(title_bar, text="💰  Budget Tracker", font=("Georgia", 20, "bold"),
                 bg=c["panel"], fg=c["text"]).pack(side="left", padx=20)
        self.balance_label = tk.Label(title_bar, text="Balance: $0.00",
                                      font=("Courier New", 14, "bold"),
                                      bg=c["panel"], fg=c["accent"])
        self.balance_label.pack(side="right", padx=20)
 
        #summary cards
        summary_frame = tk.Frame(self, bg=c["bg"], pady=10)
        summary_frame.pack(fill="x", padx=16)
 
        self.income_card  = self._make_card(summary_frame, "Total Income",  "$0.00", c["income"])
        self.expense_card = self._make_card(summary_frame, "Total Expenses", "$0.00", c["expense"])
 
        #input area
        input_frame = tk.LabelFrame(self, text=" New Transaction ", font=("Georgia", 11),
                                    bg=c["bg"], fg=c["subtext"], bd=1,
                                    relief="solid", labelanchor="nw", padx=10, pady=8)
        input_frame.pack(fill="x", padx=16, pady=(0, 10))
 
        #row 1: Type, Category, Amount
        self.type_var     = tk.StringVar(value="Expense")
        self.category_var = tk.StringVar(value="Food")
        self.amount_var   = tk.StringVar()
        self.note_var     = tk.StringVar()
 
        fields_row = tk.Frame(input_frame, bg=c["bg"])
        fields_row.pack(fill="x")
 
        self._make_field(fields_row, "Type",
                         ttk.Combobox(fields_row, textvariable=self.type_var,
                                      values=["Income", "Expense"], state="readonly", width=10))
        self._make_field(fields_row, "Category",
                         ttk.Combobox(fields_row, textvariable=self.category_var,
                                      values=["Food", "Rent", "Transport", "Entertainment",
                                              "Health", "Utilities", "Salary", "Freelance", "Other"],
                                      width=14))
        self._make_field(fields_row, "Amount ($)",
                         tk.Entry(fields_row, textvariable=self.amount_var,
                                  bg=c["entry_bg"], fg=c["text"], insertbackground=c["text"],
                                  relief="flat", width=12, font=("Courier New", 11)))
        self._make_field(fields_row, "Note (optional)",
                         tk.Entry(fields_row, textvariable=self.note_var,
                                  bg=c["entry_bg"], fg=c["text"], insertbackground=c["text"],
                                  relief="flat", width=22, font=("Courier New", 11)))
 
        add_btn = tk.Button(fields_row, text="＋ Add", font=("Georgia", 11, "bold"),
                            bg=c["accent"], fg="white", relief="flat", padx=14, pady=4,
                            cursor="hand2", command=self.handle_add)
        add_btn.pack(side="left", padx=(10, 0), pady=2)
 
        #transaction table
        table_frame = tk.Frame(self, bg=c["bg"])
        table_frame.pack(fill="both", expand=True, padx=16, pady=(0, 10))
 
        cols = ("ID", "Date", "Type", "Category", "Amount", "Note")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=10)
 
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview",
                        background=c["panel"], foreground=c["text"],
                        fieldbackground=c["panel"], rowheight=26,
                        font=("Courier New", 10))
        style.configure("Treeview.Heading",
                        background=c["border"], foreground=c["subtext"],
                        font=("Georgia", 10, "bold"), relief="flat")
        style.map("Treeview", background=[("selected", c["accent"])])
 
        widths = {"ID": 40, "Date": 90, "Type": 80, "Category": 100, "Amount": 90, "Note": 220}
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=widths[col], anchor="center")
 
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
 
        #delete button
        del_btn = tk.Button(self, text="🗑  Delete Selected", font=("Georgia", 10),
                            bg="#3d2233", fg=c["expense"], relief="flat", padx=10, pady=4,
                            cursor="hand2", command=self.handle_delete)
        del_btn.pack(pady=(0, 10))


#helpers
    def _make_card(self, parent, label, value, color):
        frame = tk.Frame(parent, bg=self.colors["panel"], padx=20, pady=10,
                         relief="flat", bd=0)
        frame.pack(side="left", expand=True, fill="both", padx=6)
        tk.Label(frame, text=label, font=("Georgia", 10), bg=self.colors["panel"],
                 fg=self.colors["subtext"]).pack()
        val_label = tk.Label(frame, text=value, font=("Courier New", 18, "bold"),
                             bg=self.colors["panel"], fg=color)
        val_label.pack()
        return val_label
 
    def _make_field(self, parent, label_text, widget):
        col = tk.Frame(parent, bg=self.colors["bg"])
        col.pack(side="left", padx=6)
        tk.Label(col, text=label_text, font=("Georgia", 9), bg=self.colors["bg"],
                 fg=self.colors["subtext"]).pack(anchor="w")
        widget.pack()


#actions
    def handle_add(self):
        try:
            amount = float(self.amount_var.get())
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter a valid number for Amount.")
            return
 
        try:
            add_transaction(
                type=self.type_var.get(),
                category=self.category_var.get(),
                amount=amount,
                note=self.note_var.get(),
                date=datetime.now().strftime("%Y-%m-%d")
            )
        except ValueError as e:
            messagebox.showerror("Error", str(e))
            return
 
        self.amount_var.set("")
        self.note_var.set("")
        self.refresh_table()
        self.refresh_summary()
 
    def handle_delete(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a transaction to delete.")
            return
        trans_id = self.tree.item(selected[0])["values"][0]
        if messagebox.askyesno("Confirm Delete", f"Delete transaction #{trans_id}?"):
            delete_transaction(trans_id)
            self.refresh_table()
            self.refresh_summary()
 
    def refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for row in get_all_transactions():
            trans_id, date, t, category, amount, note = row
            tag = "income" if t == "Income" else "expense"
            display_amount = f"${amount:,.2f}"
            self.tree.insert("", "end", values=(trans_id, date, t, category, display_amount, note or ""),
                             tags=(tag,))
        self.tree.tag_configure("income",  foreground=self.colors["income"])
        self.tree.tag_configure("expense", foreground=self.colors["expense"])
 
    def refresh_summary(self):
        income, expense = get_summary()
        balance = income - expense
        self.income_card.config(text=f"${income:,.2f}")
        self.expense_card.config(text=f"${expense:,.2f}")
        color = self.colors["income"] if balance >= 0 else self.colors["expense"]
        self.balance_label.config(text=f"Balance: ${balance:,.2f}", fg=color)
 
    def open_add_dialog(self, trans_type):
        self.type_var.set(trans_type)
        self.focus_set()
 
    def clear_all_data(self):
        if messagebox.askyesno("Clear All", "Delete ALL transactions? This cannot be undone."):
            conn = sqlite3.connect("budget.db")
            conn.execute("DELETE FROM transactions")
            conn.commit()
            conn.close()
            self.refresh_table()
            self.refresh_summary()
 
    def show_about(self):
        messagebox.showinfo("About", "Budget Tracker v1.0\n\nTrack your income and expenses.\nData saved locally in budget.db")
 
if __name__ == "__main__":
    app = BudgetApp()
    app.mainloop()
 
