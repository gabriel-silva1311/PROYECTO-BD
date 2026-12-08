from flask import Blueprint, render_template, request, redirect, url_for, session
import datos_mongo_resenas as datos
from rutas_auth import requiere_admin

resenas_bp = Blueprint("resenas", __name__)


def _usuario_en_sesion():
    return (session.get("nombre_usuario") or session.get("usuario") or "").strip()


@resenas_bp.route("/resenas", methods=["GET"])
def vista_resenas():
    estrellas_str = request.args.get("estrellas", "").strip()
    try:
        filtro_estrellas = int(estrellas_str) if estrellas_str else None
        if filtro_estrellas not in (1, 2, 3, 4, 5):
            filtro_estrellas = None
    except ValueError:
        filtro_estrellas = None

    estado = datos.listar_resenas(filtro_estrellas=filtro_estrellas)
    sabores = datos.obtener_sabores_activos()

    return render_template(
        "resenas.html",
        resenas=estado["resenas"],
        total_general=estado["total_general"],
        promedio=estado["promedio"],
        filtro_estrellas=filtro_estrellas,
        sabores=sabores,
        etiquetas_disponibles=datos.ETIQUETAS_DISPONIBLES,
        mensaje=session.pop("mensaje_resenas", None),
        error=session.pop("error_resenas", None),
    )


@resenas_bp.route("/resenas/crear", methods=["POST"])
def crear_resena_ruta():
    autor = request.form.get("autor", "").strip() or _usuario_en_sesion()
    calificacion = request.form.get("calificacion", "5")
    sabor_favorito = request.form.get("sabor_favorito", "").strip()
    etiquetas = request.form.getlist("etiquetas")
    comentario = request.form.get("comentario", "").strip()

    try:
        datos.crear_resena(autor, calificacion, comentario, sabor_favorito, etiquetas)
        session["mensaje_resenas"] = "Tu reseña fue publicada correctamente."
    except ValueError as e:
        session["error_resenas"] = str(e)

    return redirect(url_for("resenas.vista_resenas"))


@resenas_bp.route("/resenas/<resena_id>/responder", methods=["POST"])
def responder_resena_ruta(resena_id):
    rol = (session.get("rol") or "cliente").strip().lower()
    es_admin = rol == "admin"
    autor = request.form.get("autor", "").strip() or _usuario_en_sesion()
    mensaje = request.form.get("mensaje", "").strip()

    try:
        datos.agregar_respuesta(resena_id, autor, mensaje, es_admin=es_admin, rol=rol)
        session["mensaje_resenas"] = "Respuesta agregada al hilo."
    except ValueError as e:
        session["error_resenas"] = str(e)

    return redirect(url_for("resenas.vista_resenas"))


@resenas_bp.route("/resenas/<resena_id>/eliminar", methods=["POST"])
@requiere_admin
def eliminar_resena_ruta(resena_id):
    try:
        datos.eliminar_resena(resena_id)
        session["mensaje_resenas"] = "Reseña eliminada por el administrador."
    except ValueError as e:
        session["error_resenas"] = str(e)
    return redirect(url_for("resenas.vista_resenas"))


@resenas_bp.route("/resenas/<resena_id>/respuestas/<respuesta_id>/eliminar", methods=["POST"])
@requiere_admin
def eliminar_respuesta_ruta(resena_id, respuesta_id):
    try:
        datos.eliminar_respuesta(resena_id, respuesta_id)
        session["mensaje_resenas"] = "Respuesta eliminada del hilo."
    except ValueError as e:
        session["error_resenas"] = str(e)
    return redirect(url_for("resenas.vista_resenas"))