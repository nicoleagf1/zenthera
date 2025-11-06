import os
from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user, login_required,
    logout_user, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

# -------------------------------
# CONFIGURACIÓN PRINCIPAL
# -------------------------------
app = Flask(__name__)
app.config['SECRET_KEY'] = 'clave-segura-123'

# Base de datos
basedir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(basedir, 'database')
os.makedirs(db_path, exist_ok=True)
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(db_path, 'users.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# -------------------------------
# MODELO DE USUARIO
# -------------------------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    apellido = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    fecha_registro = db.Column(db.DateTime, default=datetime.utcnow)
    ganancia = db.Column(db.Float, default=0.0)

# Crear tablas
with app.app_context():
    db.create_all()

# -------------------------------
# LOGIN MANAGER
# -------------------------------
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# -------------------------------
# RUTAS PRINCIPALES
# -------------------------------
@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for('admin_panel'))
        else:
            return redirect(url_for('user_home'))
    return redirect(url_for('login'))

# -------------------------------
# LOGIN
# -------------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            flash('Inicio de sesión exitoso.', 'success')
            if user.is_admin:
                return redirect(url_for('admin_panel'))
            else:
                return redirect(url_for('user_home'))
        else:
            flash('Correo o contraseña incorrectos.', 'danger')

    return render_template('login.html')

# -------------------------------
# REGISTRO
# -------------------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        apellido = request.form.get('apellido')
        email = request.form.get('email')
        password = request.form.get('password')

        if User.query.filter_by(email=email).first():
            flash('El correo ya está registrado.', 'warning')
            return redirect(url_for('register'))

        hashed_pw = generate_password_hash(password)
        new_user = User(nombre=nombre, apellido=apellido, email=email, password=hashed_pw)

        db.session.add(new_user)
        db.session.commit()
        flash('Usuario registrado con éxito. Ahora puedes iniciar sesión.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

# -------------------------------
# PANEL DE ADMINISTRACIÓN
# -------------------------------
@app.route('/admin')
@login_required
def admin_panel():
    if not current_user.is_admin:
        flash('Acceso denegado.', 'danger')
        return redirect(url_for('user_home'))

    users = User.query.all()
    return render_template('home.html', users=users)

# -------------------------------
# PANEL DE USUARIO
# -------------------------------
@app.route('/user')
@login_required
def user_home():
    if current_user.is_admin:
        return redirect(url_for('admin_panel'))
    return render_template('user_home.html')

# -------------------------------
# CLICK EN PUBLICIDAD
# -------------------------------
@app.route('/click-ad', methods=['POST'])
@login_required
def click_ad():
    user = User.query.get(current_user.id)
    user.ganancia += 0.5
    db.session.commit()
    return jsonify({'message': 'Clic registrado', 'ganancia': user.ganancia})

# -------------------------------
# LOGOUT
# -------------------------------
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Sesión cerrada correctamente.', 'info')
    return redirect(url_for('login'))

# -------------------------------
# CREAR ADMIN
# -------------------------------
@app.cli.command("create-admin")
def create_admin():
    email = input("Correo del admin: ")
    password = input("Contraseña: ")
    nombre = input("Nombre: ")
    apellido = input("Apellido: ")

    if User.query.filter_by(email=email).first():
        print("Correo ya registrado")
        return

    hashed_pw = generate_password_hash(password)
    admin_user = User(
        nombre=nombre,
        apellido=apellido,
        email=email,
        password=hashed_pw,
        is_admin=True
    )
    db.session.add(admin_user)
    db.session.commit()
    print("Administrador creado con éxito.")

# -------------------------------
# INICIO DE APP
# -------------------------------
if __name__ == '__main__':
    app.run(debug=True)




