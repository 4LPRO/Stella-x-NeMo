# import os
# import json
# from flask import Flask, request, render_template, redirect, url_for

# app = Flask(__name__, template_folder='web')

# # --- DATA PENGGUNA ---
# users = {}

# def load_users():
#     global users
#     try:
#         with open('db.json', 'r') as file:
#             users = json.load(file)
#     except FileNotFoundError:
#         print("File 'db.json' tidak ditemukan.")
#         users = {}
#     except json.JSONDecodeError:
#         print("Kesalahan dalam membaca file JSON.")
#         users = {}

# @app.route('/')
# def login_page():
#     load_users()
#     return render_template('login.html')

# @app.route('/login', methods=['POST'])
# def login():
#     username_input = request.form['username']
#     password_input = request.form['password']
    
#     if username_input in users and users[username_input]['password'] == password_input:
#         return redirect(url_for('home'))
#     else:
#         return "Login Gagal"

# @app.route('/verify', methods=['GET'])
# def verify_user():
#     result = verify()
#     if result:
#         return "Verifikasi berhasil!"
#     else:
#         return "Verifikasi gagal!"

# if __name__ == "__main__":
#     app.run(debug=True, host='0.0.0.0', port=5000)
