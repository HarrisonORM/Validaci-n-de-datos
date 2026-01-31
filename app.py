from flask import Flask
from flask import render_template, request, redirect, url_for, flash
from database import db, init_db
from models import Role, Usuario
from flask_login import LoginManager, login_user, logout_user, login_required, current_user

app = Flask(__name__)
app.secret_key = 'supersecretkey' 

# Configuración de Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login' 

@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))


init_db(app)


with app.app_context():
    db.create_all()
    
    
    if not Role.query.first():
        admin = Role(nombre='Administrador')
        conductor = Role(nombre='Conductor')
        bodega = Role(nombre='Bodega')
        db.session.add_all([admin, conductor, bodega])
        db.session.commit()
        print("¡Roles creados exitosamente!")

@app.route('/')
def home():
    return "¡Conexión exitosa! El servidor de Harrison está corriendo."

@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        # Recibimos los datos del formulario
        nombre = request.form.get('nombre')
        celular = request.form.get('celular')
        correo = request.form.get('correo')
        role_id = request.form.get('role_id')
        password = request.form.get('password')

        #  Verificamos si el correo ya existe para evitar errores en Postgres
        user_exists = Usuario.query.filter_by(correo=correo).first()
        if user_exists:
            return "El correo ya está registrado. Intenta con otro."

        #  Creamos el nuevo usuario
        nuevo_usuario = Usuario(
            nombre=nombre,
            celular=celular,
            correo=correo,
            role_id=int(role_id)
        )
        # Encriptamos la contraseña por seguridad
        nuevo_usuario.set_password(password)

        #  Guardamos en PostgreSQL
        try:
            db.session.add(nuevo_usuario)
            db.session.commit()
            print(f"Usuario {nombre} registrado con éxito")
            return redirect(url_for('login')) 
        except Exception as e:
            db.session.rollback()
            return f"Hubo un error al guardar: {e}"

    
    return render_template('registro.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        correo = request.form.get('correo')
        password = request.form.get('password')
        
        user = Usuario.query.filter_by(correo=correo).first()
        
        if user and user.check_password(password):
            login_user(user)
            # Redirigimos según el rol del usuario
            if user.rol_perfil.nombre == 'Administrador':
                return redirect(url_for('admin_panel'))
            elif user.rol_perfil.nombre == 'Conductor':
                return redirect(url_for('conductor_panel'))
            elif user.rol_perfil.nombre == 'Bodega':
                return redirect(url_for('bodega_panel'))
        
        return "Correo o contraseña incorrectos"
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/admin')
@login_required
def admin_panel():
    # Verificamos que el usuario sea Administrador
    if current_user.rol_perfil.nombre != 'Administrador':
        return "Acceso denegado. No tienes permisos para ver esta página."
    
    # Consultamos todos los usuarios para la tabla
    lista_usuarios = Usuario.query.all()
    return render_template('admin.html', empleados=lista_usuarios)

@app.route('/conductor')
@login_required
def conductor_panel():
    if current_user.rol_perfil.nombre != 'Conductor':
        return "Acceso denegado."
    return render_template('conductor.html')

@app.route('/bodega')
@login_required
def bodega_panel():
    if current_user.rol_perfil.nombre != 'Bodega':
        return "Acceso denegado."
    return render_template('bodega.html')

if __name__ == '__main__':
    app.run(debug=True)