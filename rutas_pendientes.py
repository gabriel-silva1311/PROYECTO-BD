from flask import Blueprint, render_template, request, redirect, url_for, session
import datos_mongo_pendientes as datos
from rutas_auth import requiere_login

pendientes_bp = Blueprint("pendientes", __name__)


@pendientes_bp.route("/pendientes", methods=["GET"])
@requiere_login
def vista_pendientes():
    return render_template(
        "pendientes.html",
        pedidos=datos.listar_pendientes(),
        mensaje=session.pop("mensaje_pendientes", None),
        error=session.pop("error_pendientes", None),
    )


@pendientes_bp.route("/pendientes/cancelar/<pedido_id>", methods=["POST"])
@requiere_login
def cancelar(pedido_id):
    motivo = request.form.get("motivo", "").strip()
    if not motivo:
        session["error_pendientes"] = "Debes escribir un motivo para cancelar el pedido."
        return redirect(url_for("pendientes.vista_pendientes"))

    if datos.cancelar_pendiente(pedido_id, motivo):
        session["mensaje_pendientes"] = "Pedido cancelado. No se borró y no cuenta en las ventas."
    else:
        estado = datos.obtener_estado(pedido_id)
        if estado == "pagado":
            session["error_pendientes"] = (
                "Ese pedido ya está pagado: no se cancela, se anula desde Ventas (admin)."
            )
        else:
            session["error_pendientes"] = "No se pudo cancelar: el pedido no está pendiente."
    return redirect(url_for("pendientes.vista_pendientes"))
