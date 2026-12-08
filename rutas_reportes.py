import csv
import io
from datetime import date, datetime, timedelta

from flask import Blueprint, Response, redirect, render_template, request, url_for

import datos_mongo_reportes as datos
from models.reporte import ReporteVentas
from rutas_auth import requiere_admin

reportes_bp = Blueprint("reportes", __name__)


def _leer_fechas():
    """Lee inicio y fin de la URL. Devuelve (inicio, fin, error)."""
    hoy = date.today()
    por_defecto = (hoy - timedelta(days=6), hoy)  # los últimos 7 días
    inicio_txt = request.args.get("inicio", "").strip()
    fin_txt = request.args.get("fin", "").strip()

    if not inicio_txt and not fin_txt:
        return por_defecto[0], por_defecto[1], None

    try:
        inicio = datetime.strptime(inicio_txt, "%Y-%m-%d").date()
        fin = datetime.strptime(fin_txt, "%Y-%m-%d").date()
    except ValueError:
        return por_defecto[0], por_defecto[1], "Elige una fecha de inicio y una de fin válidas."

    if fin < inicio:
        return inicio, fin, "La fecha de fin no puede ser anterior a la de inicio."
    return inicio, fin, None


@reportes_bp.route("/reportes", methods=["GET"])
@requiere_admin
def vista_reportes():
    inicio, fin, error = _leer_fechas()
    reporte = None
    if error is None:
        pedidos = datos.pedidos_pagados_en_rango(inicio, fin)
        reporte = ReporteVentas(inicio, fin, pedidos)

    return render_template(
        "reportes.html",
        inicio=inicio.isoformat(),
        fin=fin.isoformat(),
        reporte=reporte,
        error=error,
    )


@reportes_bp.route("/reportes/csv", methods=["GET"])
@requiere_admin
def descargar_csv():
    inicio, fin, error = _leer_fechas()
    if error:
        return redirect(url_for("reportes.vista_reportes", inicio=inicio, fin=fin))

    reporte = ReporteVentas(inicio, fin, datos.pedidos_pagados_en_rango(inicio, fin))

    salida = io.StringIO() 
    csv.writer(salida).writerows(reporte.filas_csv())

    # utf-8-sig agrega una marca al inicio para que Excel muestre bien las tildes
    contenido = salida.getvalue().encode("utf-8-sig")
    nombre = f"ventas_{inicio.isoformat()}_a_{fin.isoformat()}.csv"
    return Response(
        contenido,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={nombre}"},
    )