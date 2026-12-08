from flask import Blueprint, render_template, request, redirect, url_for, session
import datos_mongo_usuarios as datos
from rutas_auth import requiere_login, requiere_admin

usuarios_bp = Blueprint("usuarios", __name__)


@usuarios_bp.route("/usuarios", methods=["GET"])
@requiere_admin
def vista_usuarios():
    return render_template(
        "usuarios.html",
        usuarios=datos.listar_usuarios(),
        yo=session.get("usuario"),
        mensaje=session.pop("mensaje_usuarios", None),
        error=session.pop("error_usuarios", None),
    )


def _ejecutar(accion, ok):
    """Corre una acción; muestra el mensaje de éxito o el error de validación."""
    try:
        resultado = accion()
        session["mensaje_usuarios"] = ok(resultado)
    except ValueError as e:
        session["error_usuarios"] = str(e)
    return redirect(url_for("usuarios.vista_usuarios"))


@usuarios_bp.route("/usuarios/crear", methods=["POST"])
@requiere_admin
def crear():
    f = request.form
    return _ejecutar(
        lambda: datos.crear_usuario(f.get("nombre"), f.get("username"), f.get("password", ""), f.get("rol")),
        lambda _: "Usuario creado correctamente.",
    )


@usuarios_bp.route("/usuarios/<usuario_id>/desactivar", methods=["POST"])
@requiere_admin
def desactivar(usuario_id):
    return _ejecutar(
        lambda: datos.desactivar_usuario(usuario_id),
        lambda nombre: f"Usuario «{nombre}» desactivado. Sus pedidos anteriores se conservan.",
    )


@usuarios_bp.route("/usuarios/<usuario_id>/reactivar", methods=["POST"])
@requiere_admin
def reactivar(usuario_id):
    return _ejecutar(
        lambda: datos.reactivar_usuario(usuario_id),
        lambda nombre: f"Usuario «{nombre}» reactivado.",
    )


@usuarios_bp.route("/usuarios/<usuario_id>/password", methods=["POST"])
@requiere_admin
def password_de_otro(usuario_id):
    return _ejecutar(
        lambda: datos.cambiar_password_de(usuario_id, request.form.get("password", "")),
        lambda nombre: f"Contraseña de «{nombre}» actualizada.",
    )


@usuarios_bp.route("/cuenta/password", methods=["GET", "POST"])
@requiere_login
def mi_password():
    if request.method == "POST":
        f = request.form
        try:
            datos.cambiar_password_propia(
                session["usuario"], f.get("actual", ""), f.get("nueva", ""), f.get("confirmacion", "")
            )
            return render_template("cuenta_password.html", mensaje="Contraseña actualizada correctamente.")
        except ValueError as e:
            return render_template("cuenta_password.html", error=str(e))
    return render_template("cuenta_password.html")
