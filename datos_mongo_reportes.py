from datetime import datetime, timedelta
from database import dbConnection


def _db():
    db = dbConnection()
    if db is None:
        raise RuntimeError("No hay conexión con MongoDB.")
    return db


def pedidos_pagados_en_rango(fecha_inicio, fecha_fin):
    """Pedidos pagados cuyo pago cayó entre dos fechas, ambas incluidas.

    Recibe objetos date. Los pedidos anulados no se incluyen.
    """
    inicio = datetime.combine(fecha_inicio, datetime.min.time())
    # Se llega hasta el día siguiente a las 00:00 para incluir completo el día final
    fin = datetime.combine(fecha_fin + timedelta(days=1), datetime.min.time())

    docs = list(
        _db()["pedidos"]
        .find({"estado": "pagado", "fecha_pago": {"$gte": inicio, "$lt": fin}})
        .sort("fecha_pago", 1)
    )
    for d in docs:
        d["_id"] = str(d["_id"])
    return docs