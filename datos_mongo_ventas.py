from collections import Counter
from datetime import datetime, timedelta
from bson import ObjectId
from database import dbConnection


def _db():
    db = dbConnection()
    if db is None:
        raise RuntimeError("No hay conexión con MongoDB.")
    return db


def obtener_pedido(pedido_id):
    doc = _db()["pedidos"].find_one({"_id": ObjectId(pedido_id)})
    if doc:
        doc["_id"] = str(doc["_id"])
    return doc


def registrar_pago(pedido_id, metodo_pago, monto_recibido, cambio):
    col = _db()["pedidos"]
    pagados_previos = col.count_documents({"numero_ticket": {"$exists": True}})
    numero_ticket = pagados_previos + 1001

    col.update_one(
        {"_id": ObjectId(pedido_id)},
        {
            "$set": {
                "estado": "pagado",
                "metodo_pago": metodo_pago,
                "monto_recibido": round(float(monto_recibido), 2),
                "cambio": round(float(cambio), 2),
                "numero_ticket": numero_ticket,
                "fecha_pago": datetime.now(),
            }
        },
    )


def obtener_resumen_ventas(fecha_str):
    fecha_base = datetime.strptime(fecha_str, "%Y-%m-%d")
    inicio = fecha_base.replace(hour=0, minute=0, second=0, microsecond=0)
    fin = inicio + timedelta(days=1)

    docs = list(
        _db()["pedidos"]
        .find({"fecha_hora": {"$gte": inicio, "$lt": fin}, "estado": {"$in": ["pagado", "anulado"]}})
        .sort("fecha_hora", -1)
    )

    total_recaudado = 0.0
    cantidad_pagados = 0
    conteo_sabores = Counter()
    conteo_formatos = Counter()

    for d in docs:
        d["_id"] = str(d["_id"])
        if d.get("estado") == "pagado":
            cantidad_pagados += 1
            total_recaudado += float(d.get("total", 0))
            for item in d.get("items", []):
                if item.get("formato_nombre"):
                    conteo_formatos[item["formato_nombre"]] += 1
                for sabor in item.get("sabores_nombres", []):
                    conteo_sabores[sabor] += 1

    return {
        "pedidos": docs,
        "total_recaudado": round(total_recaudado, 2),
        "cantidad_pagados": cantidad_pagados,
        "top_sabores": conteo_sabores.most_common(3),
        "top_formatos": conteo_formatos.most_common(3),
    }


def anular_pedido(pedido_id, motivo):
    _db()["pedidos"].update_one(
        {"_id": ObjectId(pedido_id)},
        {
            "$set": {
                "estado": "anulado",
                "motivo_anulacion": motivo.strip(),
                "fecha_anulacion": datetime.now(),
            }
        },
    )