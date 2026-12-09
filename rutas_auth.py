from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from database import dbConnection

auth_bp = Blueprint("auth", __name__)


def inicializar_usuarios():
    db = dbConnection()
    if db is None:
        return
    usuarios = db["usuarios"]
    if usuarios.count_documents({}) == 0:
        usuarios.insert_many([
            {
                "username": "admin",
                "password": generate_password_hash("admin123"),
                "rol": "admin",
                "nombre": "Administrador",
            },
            {
                "username": "vendedor",
                "password": generate_password_hash("vendedor123"),
                "rol": "vendedor",
                "nombre": "Vendedor Caja",
            },
        ])


def requiere_login(f):
    @wraps(f)
    def decorador(*args, **kwargs):
        if "usuario" not in session:
            session["error_global"] = "Debes iniciar sesión para acceder a esa pantalla."
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)

    return decorador


def requiere_admin(f):
    @wraps(f)
    def decorador(*args, **kwargs):
        if "usuario" not in session:
            session["error_global"] = "Debes iniciar sesión para acceder a esa pantalla."
            return redirect(url_for("auth.login"))
        if session.get("rol") != "admin":
            session["error_pedido"] = "Acceso restringido: solo el administrador puede entrar ahí."
            return redirect(url_for("pedido.vista_pedido"))
        return f(*args, **kwargs)

    return decorador


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = dbConnection()
        if db is None:
            return render_template("login.html", error="Error de conexión con MongoDB.")

        user = db["usuarios"].find_one({"username": username})
        if user and check_password_hash(user["password"], password):
            if user.get("activo", True) is False:
                return render_template("login.html", error="Esta cuenta está desactivada. Habla con el administrador.")
            session["usuario"] = user["username"]
            session["rol"] = user["rol"]
            session["nombre_usuario"] = user.get("nombre", user["username"])
            if user["rol"] == "admin":
                return redirect(url_for("catalogo.listar_catalogo"))
            return redirect(url_for("pedido.vista_pedido"))

        return render_template("login.html", error="Usuario o contraseña incorrectos.")

    return render_template("login.html", error=session.pop("error_global", None))


@auth_bp.route("/logout")
def logout():
    session.pop("usuario", None)
    session.pop("rol", None)
    session.pop("nombre_usuario", None)
    return redirect(url_for("auth.login"))