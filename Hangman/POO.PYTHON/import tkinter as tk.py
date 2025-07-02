import tkinter as tk
from tkinter import messagebox, simpledialog
import sqlite3
import random
import datetime

# ---------- BASE DE DATOS ----------
conn = sqlite3.connect("hangman.db")
cursor = conn.cursor()

cursor.execute('''CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS words (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    word TEXT,
    theme TEXT,
    difficulty TEXT)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    word TEXT,
    result TEXT,
    attempts INTEGER,
    date TEXT,
    FOREIGN KEY(user_id) REFERENCES users(id))''')

conn.commit()

# ---------- FUNCIONES ----------
def register_user(username, password):
    try:
        cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def login_user(username, password):
    cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    return cursor.fetchone()

def add_word(word, theme, difficulty):
    cursor.execute("INSERT INTO words (word, theme, difficulty) VALUES (?, ?, ?)", (word.lower(), theme, difficulty))
    conn.commit()

def get_words(theme, difficulty):
    cursor.execute("SELECT word FROM words WHERE theme=? AND difficulty=?", (theme, difficulty))
    return [row[0] for row in cursor.fetchall()]

def record_game(user_id, word, result, attempts):
    date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("INSERT INTO history (user_id, word, result, attempts, date) VALUES (?, ?, ?, ?, ?)",
                   (user_id, word, result, attempts, date))
    conn.commit()

def get_history(user_id):
    cursor.execute("SELECT word, result, attempts, date FROM history WHERE user_id=?", (user_id,))
    return cursor.fetchall()

# ---------- INTERFAZ ----------
class HangmanApp:
    def __init__(self, master):
        self.master = master
        self.master.title("Juego del Ahorcado")
        self.user = None
        self.login_screen()

    def login_screen(self):
        self.clear_screen()
        tk.Label(self.master, text="Usuario:").pack()
        self.entry_user = tk.Entry(self.master)
        self.entry_user.pack()
        tk.Label(self.master, text="Contraseña:").pack()
        self.entry_pass = tk.Entry(self.master, show="*")
        self.entry_pass.pack()

        tk.Button(self.master, text="Iniciar Sesión", command=self.login).pack()
        tk.Button(self.master, text="Registrarse", command=self.register).pack()

    def clear_screen(self):
        for widget in self.master.winfo_children():
            widget.destroy()

    def login(self):
        username = self.entry_user.get()
        password = self.entry_pass.get()
        user = login_user(username, password)
        if user:
            self.user = user
            self.main_menu()
        else:
            messagebox.showerror("Error", "Credenciales incorrectas")

    def register(self):
        username = self.entry_user.get()
        password = self.entry_pass.get()
        if register_user(username, password):
            messagebox.showinfo("Registrado", "Usuario creado correctamente")
        else:
            messagebox.showerror("Error", "Nombre de usuario ya existe")

    def main_menu(self):
        self.clear_screen()
        tk.Label(self.master, text=f"Bienvenido, {self.user[1]}").pack()
        tk.Button(self.master, text="Agregar Palabra", command=self.add_word_screen).pack()
        tk.Button(self.master, text="Jugar", command=self.choose_theme_difficulty).pack()
        tk.Button(self.master, text="Historial", command=self.view_history).pack()
        tk.Button(self.master, text="Salir", command=self.login_screen).pack()

    def add_word_screen(self):
        self.clear_screen()
        tk.Label(self.master, text="Palabra:").pack()
        entry_word = tk.Entry(self.master)
        entry_word.pack()
        tk.Label(self.master, text="Temática:").pack()
        entry_theme = tk.Entry(self.master)
        entry_theme.pack()
        tk.Label(self.master, text="Dificultad (Fácil/Media/Difícil):").pack()
        entry_diff = tk.Entry(self.master)
        entry_diff.pack()

        def save():
            add_word(entry_word.get(), entry_theme.get(), entry_diff.get())
            messagebox.showinfo("Éxito", "Palabra agregada")
            self.main_menu()

        tk.Button(self.master, text="Guardar", command=save).pack()
        tk.Button(self.master, text="Volver", command=self.main_menu).pack()

    def choose_theme_difficulty(self):
        self.clear_screen()
        tk.Label(self.master, text="Temática:").pack()
        entry_theme = tk.Entry(self.master)
        entry_theme.pack()
        tk.Label(self.master, text="Dificultad:").pack()
        entry_diff = tk.Entry(self.master)
        entry_diff.pack()

        def start_game():
            words = get_words(entry_theme.get(), entry_diff.get())
            if words:
                word = random.choice(words)
                self.start_game(word)
            else:
                messagebox.showerror("Error", "No hay palabras disponibles")

        tk.Button(self.master, text="Iniciar Juego", command=start_game).pack()
        tk.Button(self.master, text="Volver", command=self.main_menu).pack()

    def start_game(self, word):
        self.clear_screen()
        hidden = ['_' for _ in word]
        attempts = 6
        guessed = set()

        lbl_word = tk.Label(self.master, text=" ".join(hidden))
        lbl_word.pack()
        lbl_attempts = tk.Label(self.master, text=f"Intentos restantes: {attempts}")
        lbl_attempts.pack()
        entry_letter = tk.Entry(self.master)
        entry_letter.pack()

        def guess():
            nonlocal attempts
            letter = entry_letter.get().lower()
            if not letter.isalpha() or len(letter) != 1:
                return
            if letter in guessed:
                return
            guessed.add(letter)

            if letter in word:
                for i, l in enumerate(word):
                    if l == letter:
                        hidden[i] = letter
                lbl_word.config(text=" ".join(hidden))
            else:
                attempts -= 1
                lbl_attempts.config(text=f"Intentos restantes: {attempts}")

            if "_" not in hidden:
                messagebox.showinfo("Ganaste", f"La palabra era: {word}")
                record_game(self.user[0], word, "Ganado", 6 - attempts)
                self.main_menu()
            elif attempts == 0:
                messagebox.showinfo("Perdiste", f"La palabra era: {word}")
                record_game(self.user[0], word, "Perdido", 6)
                self.main_menu()

        tk.Button(self.master, text="Adivinar", command=guess).pack()

    def view_history(self):
        self.clear_screen()
        history = get_history(self.user[0])
        for record in history:
            tk.Label(self.master, text=f"{record[3]} - Palabra: {record[0]}, Resultado: {record[1]}, Intentos: {record[2]}").pack()
        tk.Button(self.master, text="Volver", command=self.main_menu).pack()

# ---------- EJECUCIÓN ----------
root = tk.Tk()
app = HangmanApp(root)
root.mainloop()
