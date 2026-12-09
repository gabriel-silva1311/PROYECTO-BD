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

    estado = pedido.get("estado")
    if estado == "pagado":
        return redirect(url_for("ventas.vista_ticket", pedido_id=pedido_id))
    if estado == "anulado":
        session["error_pedido"] = "No se puede cobrar un pedido que ya fue anulado."
        return redirect(url_for("pedido.vista_pedido"))

    total = round(float(pedido.get("total", 0)), 2)

    if request.method == "POST":
        metodo = request.form.get("metodo_pago", "Efectivo").strip()
        if metodo not in ("Efectivo", "QR", "Tarjeta"):
            return render_template("pago.html", pedido=pedido, error="Método de pago inválido.")

        if metodo == "Efectivo":
            try:
                monto_recibido = round(float(request.form.get("monto_recibido", 0)), 2)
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

        cajero = (session.get("nombre_usuario") or session.get("usuario") or "sistema").strip()
        try:
            datos.registrar_pago(pedido_id, metodo, monto_recibido, cambio, cajero=cajero)
        except ValueError as e:
            return render_template("pago.html", pedido=pedido, error=str(e))

        return redirect(url_for("ventas.vista_ticket", pedido_id=pedido_id))

    return render_template("pago.html", pedido=pedido)


@ventas_bp.route("/ticket/<pedido_id>", methods=["GET"])
@requiere_login
def vista_ticket(pedido_id):
    es_reimpresion = request.args.get("reimpresion") == "1"
    if es_reimpresion:
        datos.registrar_reimpresion(pedido_id)
    pedido = datos.obtener_pedido(pedido_id)
    if not pedido:
        session["error_pedido"] = "Ticket no encontrado."
        return redirect(url_for("pedido.vista_pedido"))
<<<<<<< Updated upstream
    if pedido.get("estado") == "pendiente":
        return redirect(url_for("ventas.vista_pago", pedido_id=pedido_id))
    return render_template("ticket.html", pedido=pedido)
=======
    return render_template("ticket.html", pedido=pedido, es_reimpresion=es_reimpresion)


@ventas_bp.route("/tickets", methods=["GET"])
@requiere_login
def vista_tickets():
    ticket_q = request.args.get("ticket", "").strip()
    fecha_q = request.args.get("fecha", "").strip()
    estado_q = request.args.get("estado", "").strip()

    tickets = datos.buscar_tickets(ticket_q, fecha_q, estado_q)
    return render_template(
        "tickets.html",
        tickets=tickets,
        filtros={"ticket": ticket_q, "fecha": fecha_q, "estado": estado_q},
        mensaje=session.pop("mensaje_tickets", None),
        error=session.pop("error_tickets", None),
    )
>>>>>>> Stashed changes


@ventas_bp.route("/ventas", methods=["GET"])
@requiere_admin
def vista_ventas():
    fecha_sel = request.args.get("fecha", "").strip() or date.today().isoformat()
    try:
        resumen = datos.obtener_resumen_ventas(fecha_sel)
    except ValueError:
        fecha_sel = date.today().isoformat()
        resumen = datos.obtener_resumen_ventas(fecha_sel)

    caja_abierta = datos.obtener_caja_abierta()
    estado_caja = datos.calcular_estado_caja(caja_abierta) if caja_abierta else None

    return render_template(
        "ventas.html",
        fecha=fecha_sel,
        resumen=resumen,
        caja_abierta=caja_abierta,
        estado_caja=estado_caja,
        mensaje=session.pop("mensaje_ventas", None),
        error=session.pop("error_ventas", None),
    )


@ventas_bp.route("/ventas/anular/<pedido_id>", methods=["POST"])
@requiere_admin
def anular_pedido_ruta(pedido_id):
    motivo = request.form.get("motivo", "").strip()
    fecha_volver = request.form.get("fecha", date.today().isoformat())
    origen = request.form.get("origen", "ventas")

    if not motivo:
        msg_err = "Debes escribir un motivo obligatorio para anular el ticket."
        if origen == "tickets":
            session["error_tickets"] = msg_err
            return redirect(url_for("ventas.vista_tickets"))
        session["error_ventas"] = msg_err
        return redirect(url_for("ventas.vista_ventas", fecha=fecha_volver))

    if datos.anular_pedido(pedido_id, motivo, session.get("usuario", "admin")):
        msg_ok = "Ticket marcado como anulado y descontado del total recaudado."
        if origen == "tickets":
            session["mensaje_tickets"] = msg_ok
            return redirect(url_for("ventas.vista_tickets"))
        session["mensaje_ventas"] = msg_ok
    else:
        msg_err = "No se pudo anular el ticket (puede que ya estuviera anulado)."
        if origen == "tickets":
            session["error_tickets"] = msg_err
            return redirect(url_for("ventas.vista_tickets"))
        session["error_ventas"] = msg_err

    return redirect(url_for("ventas.vista_ventas", fecha=fecha_volver))


@ventas_bp.route("/caja/abrir", methods=["POST"])
@requiere_admin
def abrir_caja_ruta():
    try:
        monto_inicial = float(request.form.get("monto_inicial", 0))
        datos.abrir_caja(monto_inicial, session.get("usuario", "admin"))
        session["mensaje_ventas"] = f"Caja abierta con monto inicial de Bs {monto_inicial:.2f}."
    except ValueError as e:
        session["error_ventas"]