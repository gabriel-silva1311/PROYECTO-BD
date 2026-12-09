from flask import Blueprint, render_template, request, redirect, url_for, session
import datos_mongo_promociones as datos
from rutas_auth import requiere_admin

promociones_bp = Blueprint("promociones", __name__)


@promociones_bp.route("/promociones", methods=["GET"])
@requiere_admin
def vista_promociones():
    return render_template(
        "promociones.html",
        promociones=datos.listar_promociones(solo_vigentes=False),
        mensaje=session.pop("mensaje_promos", None),
        error=session.pop("error_promos", None),
    )


@promociones_bp.route("/promociones/crear", methods=["POST"])
@requiere_admin
def crear():
    try:
        datos.crear_promocion(
            request.form.get("titulo"),
            request.form.get("descripcion"),
            request.form.get("tipo", "combo"),
            request.form.get("precio_combo", 0),
            request.form.get("porcentaje", 0),
            request.form.get("monto_minimo", 0),
            request.form.get("fecha_inicio", ""),
            request.form.get("fecha_fin", ""),
            request.form.get("activo") == "on",
        )
        session["mensaje_promos"] = "Promoción o combo creado correctamente."
    except ValueError as e:
        session["error_promos"] = str(e)
    return redirect(url_for("promociones.vista_promociones"))


@promociones_bp.route("/promociones/<promo_id>/editar", methods=["POST"])
@requiere_admin
def editar(promo_id):
    try:
        datos.actualizar_promocion(
            promo_id,
            request.form.get("titulo"),
            request.form.get("descripcion"),
            request.form.get("tipo", "combo"),
            request.form.get("precio_combo", 0),
            request.form.get("porcentaje", 0),
            request.form.get("monto_minimo", 0),
            request.form.get("fecha_inicio", ""),
            request.form.get("fecha_fin", ""),
            request.form.get("activo") == "on",
        )
        session["mensaje_promos"] = "Promoción actualizada correctamente."
    except ValueError as e:
        session["error_promos"] = str(e)
    return redirect(url_for("promociones.vista_promociones"))


@promociones_bp.route("/promociones/<promo_id>/toggle", methods=["POST"])
@requiere_admin
def toggle(promo_id):
    datos.alternar_promocion(promo_id)
    return redirect(url_for("promociones.vista_promociones"))


@promociones_bp.route("/promociones/<promo_id>/eliminar", methods=["POST"])
@requiere_admin
def eliminar(promo_id):
    try:
        datos.eliminar_promocion(promo_id)
        session["mensaje_promos"] = "Promoción eliminada."
    except ValueError as e:
        session["error_promos"] = str(e)
    return redirect(url_for("promociones.vista_promociones"))