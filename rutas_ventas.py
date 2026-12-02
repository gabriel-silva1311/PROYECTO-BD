from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, session
import datos_mongo_ventas as datos
from rutas_auth import requiere_login, requiere_admin

ventas_bp = Blueprint("ventas", __name__)


@ventas_bp.route("/pago/<pedido_id>", methods=["GET", "POST"])
@requiere_login
def vista_pago(pedido_id):
    pedido = datos.obtener_pedido(pedido_id)
    if not pedido:
        session["error_pedido"] = "Pedido no encontrado."
        return redirect(url_for("pedido.vista_pedido"))

    if pedido.get("estado") == "pagado":
        return redirect(url_for("ventas.vista_ticket", pedido_id=pedido_id))

    total = float(pedido.get("total", 0))

    if request.method == "POST":
        metodo = request.form.get("metodo_pago", "Efectivo")
        if metodo not in ("Efectivo", "QR", "Tarjeta"):
            return render_template("pago.html", pedido=pedido, error="Método de pago inválido.")

        if metodo == "Efectivo":
            try:
                monto_recibido = float(request.form.get("monto_recibido", 0))
            except ValueError:
                return render_template("pago.html", pedido=pedido, error="Ingresa un monto recibido válido.")

            if monto_recibido < total:
                return render_template(
                    "pago.html",
                    pedido=pedido,
                    error=f"El monto recibido (Bs {monto_recibido:.2f}) es menor al total (Bs {total:.2f}).",
                )
            cambio = round(monto_recibido - total, 2)
        else:
            monto_recibido = total
            cambio = 0.0

        datos.registrar_pago(pedido_id, metodo, monto_recibido, cambio)
        return redirect(url_for("ventas.vista_ticket", pedido_id=pedido_id))

    return render_template("pago.html", pedido=pedido)


@ventas_bp.route("/ticket/<pedido_id>", methods=["GET"])
@requiere_login
def vista_ticket(pedido_id):
    pedido = datos.obtener_pedido(pedido_id)
    if not pedido:
        session["error_pedido"] = "Ticket no encontrado."
        return redirect(url_for("pedido.vista_pedido"))
    return render_template("ticket.html", pedido=pedido)


@ventas_bp.route("/ventas", methods=["GET"])
@requiere_admin
def vista_ventas():
    fecha_sel = request.args.get("fecha", "").strip() or date.today().isoformat()
    try:
        resumen = datos.obtener_resumen_ventas(fecha_sel)
    except ValueError:
        fecha_sel = date.today().isoformat()
        resumen = datos.obtener_resumen_ventas(fecha_sel)

    return render_template(
        "ventas.html",
        fecha=fecha_sel,
        resumen=resumen,
        mensaje=session.pop("mensaje_ventas", None),
        error=session.pop("error_ventas", None),
    )


@ventas_bp.route("/ventas/anular/<pedido_id>", methods=["POST"])
@requiere_admin
def anular_pedido_ruta(pedido_id):
    motivo = request.form.get("motivo", "").strip()
    fecha_volver = request.form.get("fecha", date.today().isoformat())

    if not motivo:
        session["error_ventas"] = "Debes escribir un motivo obligatorio para anular el pedido."
        return redirect(url_for("ventas.vista_ventas", fecha=fecha_volver))

    datos.anular_pedido(pedido_id, motivo)
    session["mensaje_ventas"] = "Pedido marcado como anulado y descontado del total recaudado."
    return redirect(url_for("ventas.vista_ventas", fecha=fecha_volver))