from functools import wraps
from flask import Blueprint , render_template, request, redirect, url_for, session
auth_bp = Blueprint("auth", __name__)
# ---------- protección de pantallas ----------
def _comprobar(roles):
    """None si puede pasar; si no, la respuesta (ir al login o 'sin permiso')."""
    if "usuario" not in session:
        # solo se recuerda la página si era de lectura (GET); un POST no se puede repetir
        destino = request.path if request.method == "GET" else None
        return redirect(url_for("auth.login", next=destino))
    if session.get("rol") not in roles:
        return render_template("sin_permiso.html"), 403
    return None


def rol_requerido(*roles):
    """Para proteger UNA ruta:  @rol_requerido("administrador")"""
    def decorador(vista):
        @wraps(vista)
        def envoltura(*args, **kwargs):
            respuesta = _comprobar(roles)
            return respuesta if respuesta is not None else vista(*args, **kwargs)
        return envoltura
    return decorador


def proteger_blueprint(blueprint, *roles):
    """Para proteger TODAS las rutas de un blueprint de una vez."""
    @blueprint.before_request
    def _verificar():
        return _comprobar(roles)


def _destino_seguro(destino):
    """Solo se permite volver a páginas de este mismo sitio."""
    if destino and destino.startswith("/") and not destino.startswith("//"):
        return destino
    return None


# ---------- iniciar y cerrar sesión ----------
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        clave = request.form.get("clave", "")
        if not usuario or not clave:
            error = "Escribe tu usuario y tu contraseña."
        else:
            try:
                datos = obtener_usuario(usuario)
            except Exception:
                datos = None
                error = "No se pudo consultar la base de datos."
            if datos and clave_correcta(datos, clave):
                session.clear()
                session["usuario"] = datos["usuario"]
                session["rol"] = datos["rol"]
                por_defecto = url_for("auth.panel_admin") if datos["rol"] == "administrador" \
                    else url_for("pedido.vista_pedido")
                return redirect(_destino_seguro(request.form.get("next")) or por_defecto)
            error = error or "Usuario o contraseña incorrectos."
    return render_template("login.html", error=error, next=request.args.get("next", ""))


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.login"))


# ---------- panel del administrador (provisional) ----------
@auth_bp.route("/admin")
@rol_requerido("administrador")
def panel_admin():
    """Pantalla solo para administrador. Cuando existan el catálogo (HU-01) y las
    ventas (HU-05), esas pantallas se protegen igual con @rol_requerido("administrador")."""
    return render_template("admin.html")