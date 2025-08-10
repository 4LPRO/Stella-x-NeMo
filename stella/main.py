import os
import json
from flask import Flask, request, render_template, redirect, url_for, session
import multiprocessing  # Menambahkan multiprocessing untuk menjalankan Flask dan ASR secara paralel
from add_new_user import add_new_user  # Memanggil fungsi add_new_user untuk pendaftaran
from verify_user import verify  # Verifikasi suara pengguna
from asr import listen_and_record_triggered, run_verification_system  # Impor fungsi untuk perekaman dan verifikasi

app = Flask(__name__, template_folder='web')
app.secret_key = 'your_secret_key'  # For session management

# --- DATA PENGGUNA ---
users = {}

# Fungsi untuk memuat data pengguna
def load_users():
    global users
    try:
        if os.path.exists('db.json') and os.path.getsize('db.json') > 0:
            with open('db.json', 'r') as file:
                users = json.load(file)
        else:
            users = {}
            with open('db.json', 'w') as file:
                json.dump(users, file)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        logging.error(f"Error loading users: {e}")
        users = {}  # Tetap buat users kosong dan lanjutkan proses

# Fungsi untuk memeriksa apakah ada pengguna admin
def is_admin_exists():
    for user, details in users.items():
        if details['role'] == 'admin':
            return True
    return False

# Fungsi untuk menambah pengguna
def register_user(username, password):
    global users
    if username not in users:
        users[username] = {"password": password, "embedding": None}
        with open('db.json', 'w') as file:
            json.dump(users, file)
        return True
    return False

# Fungsi untuk memulai perekaman suara dan verifikasi
def start_verification(username):
    if not os.path.exists('recordings'):
        os.makedirs('recordings')  # Membuat folder jika belum ada
    
    save_path = f'./recordings/{username}.wav'
    listen_and_record_triggered(save_path)  # Menyimpan hasil perekaman suara ke file

    embedding_path = add_new_user(username)  # Menambahkan pengguna baru dengan perekaman suara dan menyimpan embedding
    if embedding_path:
        users[username]["embedding"] = embedding_path
        with open('db.json', 'w') as file:
            json.dump(users, file)

    run_verification_system()  # Memulai proses verifikasi suara di backend

# Fungsi untuk menangani pendaftaran dan verifikasi
def handle_registration(username, password):
    if register_user(username, password):
        role = "admin" if len(users) == 1 else "user"
        users[username]["role"] = role
        with open('db.json', 'w') as file:
            json.dump(users, file)

        # Memulai proses perekaman suara dan verifikasi pengguna
        start_verification(username)
        session['username'] = username  # Set session untuk login setelah pendaftaran
        return True
    return False

# --- Route untuk Halaman Utama ---
@app.route('/')
def home():
    load_users()  # Memuat daftar pengguna
    if 'username' in session:  # Jika sudah login, tampilkan halaman utama
        return render_template('dashboard.html', username=session['username'], users=users)
    return redirect(url_for('login'))

# --- Route untuk login ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    load_users()  # Memuat daftar pengguna

    # Periksa apakah sudah ada admin
    admin_exists = is_admin_exists()

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        load_users()
        if username in users and users[username]['password'] == password:
            session['username'] = username  # Simpan username di session
            return redirect(url_for('home'))
        else:
            return "Login Gagal. Username atau password salah."

    return render_template('login.html', admin_exists=admin_exists)

# --- Route untuk pendaftaran pengguna ---
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        if handle_registration(username, password):
            return redirect(url_for('home'))  # Setelah pendaftaran selesai, langsung ke halaman dashboard
        else:
            return "Username sudah terdaftar."
    return render_template('register.html')

# Fungsi untuk logout
@app.route('/logout')
def logout():
    session.pop('username', None)  # Hapus session login
    return redirect(url_for('login'))

# Fungsi untuk verifikasi pengguna
@app.route('/verify', methods=['GET'])
def verify_user():
    result = verify()  # Panggil fungsi verifikasi suara
    if result:
        return "Verifikasi berhasil!"
    else:
        return "Verifikasi gagal!"

# Fungsi untuk menjalankan server Flask di background
def run_flask():
    app.run(debug=True, host='0.0.0.0', port=8080, use_reloader=False)

if __name__ == "__main__":
    # Mulai Flask server dan ASR secara paralel menggunakan multiprocessing
    flask_process = multiprocessing.Process(target=run_flask)
    flask_process.start()  # Flask berjalan di latar belakang

    run_verification_system()  # Menjalankan ASR di proses utama
