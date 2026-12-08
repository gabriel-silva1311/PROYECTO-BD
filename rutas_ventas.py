from datetime import date, timedelta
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

    if not motivo:
        session["error_ventas"] = "Debes escribir un motivo obligatorio para anular el pedido."
        return redirect(url_for("ventas.vista_ventas", fecha=fecha_volver))

    datos.anular_pedido(pedido_id, motivo)
    session["mensaje_ventas"] = "Pedido marcado como anulado y descontado del total recaudado."
    return redirect(url_for("ventas.vista_ventas", fecha=fecha_volver))

@ventas_bp.route("/caja/abrir", methods=["POST"])
@requiere_admin
def abrir_caja_ruta():
    try:
        monto_inicial = float(request.form.get("monto_inicial", 0))
        datos.abrir_caja(monto_inicial, session.get("usuario", "admin"))
        session["mensaje_ventas"] = f"Caja abierta con monto inicial de Bs {monto_inicial:.2f}."
    except ValueError as e:
        session["error_ventas"] = str(e)
    return redirect(url_for("ventas.vista_ventas"))


@ventas_bp.route("/caja/cerrar", methods=["POST"])
@requiere_admin
def cerrar_caja_ruta():
    caja_id = request.form.get("caja_id", "").strip()
    try:
        efectivo_contado = float(request.form.get("efectivo_contado", 0))
        diferencia = datos.cerrar_caja(caja_id, efectivo_contado, session.get("usuario", "admin"))
        if diferencia == 0:
            session["mensaje_ventas"] = "Caja cerrada exactamente sin diferencias."
        elif diferencia > 0:
            session["mensaje_ventas"] = f"Caja cerrada con sobrante de Bs {diferencia:.2f}."
        else:
            session["error_ventas"] = f"Caja cerrada con faltante de Bs {abs(diferencia):.2f}."
    except ValueError as e:
        session["error_ventas"] = str(e)
    return redirect(url_for("ventas.vista_ventas"))


@ventas_bp.route("/caja/historial", methods=["GET"])
@requiere_admin
def historial_cajas():
    cajas = datos.listar_cajas_cerradas()
    return render_template("caja_historial.html", cajas=cajas)


@ventas_bp.route("/caja/<caja_id>", methods=["GET"])
@requiere_admin
def detalle_caja(caja_id):
    detalle = datos.obtener_detalle_caja(caja_id)
    if not detalle:
        session["error_ventas"] = "No se encontró el cierre de caja solicitado."
        return redirect(url_for("ventas.historial_cajas"))
    return render_template("caja_detalle.html", caja=detalle["caja"], estado=detalle["estado"])


@ventas_bp.route("/reportes", methods=["GET"])
@requiere_admin
def reporte_ventas():
    hoy = date.today()
    hace_7_dias = hoy - timedelta(days=6)
    fecha_inicio = request.args.get("fecha_inicio", "").strip() or hace_7_dias.isoformat()
    fecha_fin = request.args.get("fecha_fin", "").strip() or hoy.isoformat()

    try:
        reporte = datos.obtener_reporte_rango(fecha_inicio, fecha_fin)
    except ValueError:
        fecha_inicio = hace_7_dias.isoformat()
        fecha_fin = hoy.isoformat()
        reporte = datos.obtener_reporte_rango(fecha_inicio, fecha_fin)

    return render_template(
        "reportes.html",
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        reporte=reporte,
    )
@ventas_bp.route("/caja/movimientos", methods=["GET"])
@requiere_admin
def vista_movimientos_caja():
    tipo_sel = request.args.get("tipo", "").strip().lower()
    if tipo_sel not in ("ingreso", "retiro"):
        tipo_sel = ""

    caja_abierta = datos.obtener_caja_abierta()
    estado_caja = datos.calcular_estado_caja(caja_abierta) if caja_abierta else None

    resumen_mov = datos.listar_movimientos_caja(
        caja_id=caja_abierta["_id"] if caja_abierta else None,
        tipo=tipo_sel or None,
    )

    return render_template(
        "caja_movimientos.html",
        caja_abierta=caja_abierta,
        estado_caja=estado_caja,
        resumen_mov=resumen_mov,
        tipo_sel=tipo_sel,
        mensaje=session.pop("mensaje_movimientos", None),
        error=session.pop("error_movimientos", None),
    )


@ventas_bp.route("/caja/movimientos/registrar", methods=["POST"])
@requiere_admin
def registrar_movimiento_ruta():
    tipo = request.form.get("tipo", "").strip().lower()
    motivo = request.form.get("motivo", "").strip()
    origen = request.form.get("origen", "movimientos")

    try:
        monto = float(request.form.get("monto", 0))
        datos.registrar_movimiento_caja(tipo, monto, motivo, session.get("usuario", "admin"))
        etiqueta = "Ingreso" if tipo == "ingreso" else "Retiro"
        msg = f"{etiqueta} de Bs {monto:.2f} registrado correctamente."
        if origen == "ventas":
            session["mensaje_ventas"] = msg
        else:
            session["mensaje_movimientos"] = msg
    except ValueError as e:
        if origen == "ventas":
            session["error_ventas"] = str(e)
        else:
            session["error_movimientos"] = str(e)

    if origen == "ventas":
        return redirect(url_for("ventas.vista_ventas"))
    return redirect(url_for("ventas.vista_movimientos_caja"))


@ventas_bp.route("/caja/movimientos/eliminar/<movimiento_id>", methods=["POST"])
@requiere_admin
def eliminar_movimiento_ruta(movimiento_id):
    try:
        datos.eliminar_movimiento_caja(movimiento_id)
        session["mensaje_movimientos"] = "Movimiento eliminado de la caja actual."
    except ValueError as e:
        session["error_movimientos"] = str(e)
    return redirect(url_for("ventas.vista_movimientos_caja"))