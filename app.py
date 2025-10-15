from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user,
    login_required, logout_user, current_user
)
from flask_bcrypt import Bcrypt
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///citas.db'
app.config['SECRET_KEY'] = 'clave-super-secreta'  # cámbiala en producción

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# =======================
# MODELOS
# =======================
class Usuario(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario = db.Column(db.String(80), unique=True, nullable=False)
    contrasena = db.Column(db.String(200), nullable=False)

class Cita(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('usuario.id'))
    nombre = db.Column(db.String(100), nullable=False)
    fecha = db.Column(db.String(20), nullable=False)
    hora = db.Column(db.String(10), nullable=False)
    descripcion = db.Column(db.String(200))
    tipo = db.Column(db.String(50), default='Otro')

@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))

with app.app_context():
    db.create_all()

# =======================
# RUTAS DE AUTENTICACIÓN
# =======================

@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        usuario = request.form['usuario']
        contrasena = request.form['contrasena']
        if Usuario.query.filter_by(usuario=usuario).first():
            flash('El usuario ya existe', 'danger')
            return redirect(url_for('registro'))
        hash_pw = bcrypt.generate_password_hash(contrasena).decode('utf-8')
        nuevo = Usuario(usuario=usuario, contrasena=hash_pw)
        db.session.add(nuevo)
        db.session.commit()
        flash('Registro exitoso. Ahora puedes iniciar sesión.', 'success')
        return redirect(url_for('login'))
    return render_template('registro.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        usuario = request.form['usuario']
        contrasena = request.form['contrasena']
        user = Usuario.query.filter_by(usuario=usuario).first()
        if user and bcrypt.check_password_hash(user.contrasena, contrasena):
            login_user(user)
            return redirect(url_for('index'))
        flash('Usuario o contraseña incorrectos', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Has cerrado sesión', 'info')
    return redirect(url_for('login'))

# =======================
# RUTAS PRINCIPALES
# =======================

@app.route('/')
@login_required
def index():
    return render_template('index.html')

@app.route('/api/citas')
@login_required
def api_citas():
    citas = Cita.query.filter_by(user_id=current_user.id).all()
    colores = {
        'Médico': '#0d6efd',
        'Reunión': '#198754',
        'Personal': '#fd7e14',
        'Otro': '#6c757d'
    }
    eventos = []
    for c in citas:
        eventos.append({
            "id": c.id,
            "title": f"{c.nombre} ({c.hora})",
            "start": f"{c.fecha}T{c.hora}",
            "description": c.descripcion,
            "backgroundColor": colores.get(c.tipo, '#6c757d'),
            "borderColor": colores.get(c.tipo, '#6c757d'),
            "tipo": c.tipo
        })
    return jsonify(eventos)

@app.route('/api/nueva_cita', methods=['POST'])
@login_required
def nueva_cita():
    data = request.get_json()
    cita = Cita(
        user_id=current_user.id,
        nombre=data['nombre'],
        fecha=data['fecha'],
        hora=data['hora'],
        descripcion=data.get('descripcion', ''),
        tipo=data.get('tipo', 'Otro')
    )
    db.session.add(cita)
    db.session.commit()
    return jsonify({"status": "ok"})

@app.route('/api/editar_cita/<int:id>', methods=['PUT'])
@login_required
def editar_cita(id):
    cita = Cita.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    data = request.get_json()
    cita.nombre = data['nombre']
    cita.fecha = data['fecha']
    cita.hora = data['hora']
    cita.descripcion = data['descripcion']
    cita.tipo = data.get('tipo', 'Otro')
    db.session.commit()
    return jsonify({"status": "ok"})

@app.route('/api/eliminar_cita/<int:id>', methods=['DELETE'])
@login_required
def eliminar_cita(id):
    cita = Cita.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    db.session.delete(cita)
    db.session.commit()
    return jsonify({"status": "ok"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
