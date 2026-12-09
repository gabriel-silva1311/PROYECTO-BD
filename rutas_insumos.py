from flask import Blueprint, render_template, request, redirect, url_for, session
import datos_mongo_insumos as datos
from rutas_auth import requiere_admin

insumos_bp = Blueprint("insumos", __name__)


@insumos_bp.route("/insumos", methods=["GET"])
@requiere_admin
def vista_insumos():
    solo_bajo = request.args.get("solo_bajo") == "1"
    estado = datos.listar_insumos(solo_bajo_minimo=solo_bajo)
    return render_template(
        "insumos.html",
        insumos=estado["insumos"],
        alertas=estado["alertas"],
        solo_bajo=solo_bajo,
        unidades=datos.UNIDADES_VALIDAS,
        mensaje=session.pop("mensaje_insumos", None),
        error=session.pop("error_insumos", None),
    )


@insumos_bp.route("/insumos/crear", methods=["POST"])
@requiere_admin
def crear():
    try:
        datos.crear_insumo(
            request.form.get("nombre"),
            request.form.get("unidad"),
            request.form.get("stock_actual", 0),
            request.form.get("stock_minimo", 0),
        )
        session["mensaje_insumos"] = "Insumo registrado correctamente."
    except ValueError as e:
        session["error_insumos"] = str(e)
    return redirect(url_for("insumos.vista_insumos"))


@insumos_bp.route("/insumos/<insumo_id>/ajustar", methods=["POST"])
@requiere_admin
def ajustar(insumo_id):
    operacion = request.form.get("operacion", "entrada")
    try:
        datos.ajustar_stock_insumo(insumo_id, operacion, request.form.get("cantidad", 0))
        session["mensaje_insumos"] = "Stock de insumo actualizado."
    except ValueError as e:
        session["error_insumos"] = str(e)
    return redirect(url_for("insumos.vista_insumos"))


@insumos_bp.route("/insumos/<insumo_id>/editar", methods=["POST"])
@requiere_admin
def editar(insumo_id):
    try:
        datos.actualizar_insumo(
            insumo_id,
            request.form.get("nombre"),
            request.form.get("unidad"),
            request.form.get("stock_actual", 0),
            request.form.get("stock_minimo", 0),
        )
        session["mensaje_insumos"] = "Insumo actualizado correctamente."
    except ValueError as e:
        session["error_insumos"] = str(e)
    return redirect(url_for("insumos.vista_insumos"))


@insumos_bp.route("/insumos/<insumo_id>/eliminar", methods=["POST"])
@requiere_admin
def eliminar(insumo_id):
    try:
        datos.eliminar_insumo(insumo_id)
        session["mensaje_insumos"] = "Insumo eliminado."
    except ValueError as e:
        session["error_insumos"] = str(e)
    return redirect(url_for("insumos.vista_insumos"))