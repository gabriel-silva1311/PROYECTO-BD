from collections import Counter
from datetime import datetime, timedelta
from bson import ObjectId
from database import dbConnection
from datos_recibidos_mongo_pedidos import restaurar_stock


def _db():
    db = dbConnection()
    if db is None:
        raise RuntimeError("No hay conexión con MongoDB.")
    return db


def obtener_pedido(pedido_id):
    if not ObjectId.is_valid(pedido_id):
        return None
    doc = _db()["pedidos"].find_one({"_id": ObjectId(pedido_id)})
    if doc:
        doc["_id"] = str(doc["_id"])
    return doc


<<<<<<< Updated upstream
def registrar_pago(pedido_id, metodo_pago, monto_recibido, cambio, cajero=""):
    if not ObjectId.is_valid(pedido_id):
        raise ValueError("Identificador de pedido inválido.")
=======
def registrar_pago(pedido_id, metodo_pago, monto_recibido, cambio):
    col = _db()["pedidos"]
    ultimo = col.find_one({"numero_ticket": {"$exists": True}}, sort=[("numero_ticket", -1)])
    numero_ticket = (int(ultimo["numero_ticket"]) + 1) if ultimo else 1001
>>>>>>> Stashed changes

    if metodo_pago not in ("Efectivo", "QR", "Tarjeta"):
        raise ValueError("Método de pago inválido.")

    monto = round(float(monto_recibido), 2)
    vuelto = round(float(cambio), 2)
    if monto < 0 or vuelto < 0:
        raise ValueError("Los montos del pago no pueden ser negativos.")

    col = _db()["pedidos"]
    ultimo = col.find_one(
        {"numero_ticket": {"$exists": True}},
        {"numero_ticket": 1},
        sort=[("numero_ticket", -1)],
    )
    numero_ticket = int(ultimo["numero_ticket"]) + 1 if ultimo else 1001

    resultado = col.update_one(
        {"_id": ObjectId(pedido_id), "estado": "pendiente"},
        {
            "$set": {
                "estado": "pagado",
                "metodo_pago": metodo_pago,
                "monto_recibido": monto,
                "cambio": vuelto,
                "numero_ticket": numero_ticket,
                "fecha_pago": datetime.now(),
                "cajero": (cajero or "").strip() or "sistema",
            }
        },
    )
    if resultado.modified_count == 0:
        raise ValueError("El pedido ya fue pagado, anulado o no existe.")

    return numero_ticket

def _acumular_metodo(desglose, metodo_pago, monto):
    clave = (metodo_pago or "Efectivo").strip().lower()
    if clave == "efectivo":
        desglose["Efectivo"] = round(desglose["Efectivo"] + monto, 2)
    elif clave == "qr":
        desglose["QR"] = round(desglose["QR"] + monto, 2)
    elif clave == "tarjeta":
        desglose["Tarjeta"] = round(desglose["Tarjeta"] + monto, 2)


def obtener_resumen_ventas(fecha_str):
    fecha_base = datetime.strptime(fecha_str, "%Y-%m-%d")
    inicio = fecha_base.replace(hour=0, minute=0, second=0, microsecond=0)
    fin = inicio + timedelta(days=1)

    docs = list(
        _db()["pedidos"]
        .find({
            "estado": {"$in": ["pagado", "anulado"]},
            "$or": [
                {"fecha_pago": {"$gte": inicio, "$lt": fin}},
                {"fecha_pago": {"$exists": False}, "fecha_hora": {"$gte": inicio, "$lt": fin}},
            ],
        })
        .sort("fecha_pago", -1)
    )

    total_recaudado = 0.0
    cantidad_pagados = 0
    desglose_metodos = {"Efectivo": 0.0, "QR": 0.0, "Tarjeta": 0.0}
    conteo_sabores = Counter()
    conteo_formatos = Counter()

    for d in docs:
        d["_id"] = str(d["_id"])
        if d.get("estado") == "pagado":
            cantidad_pagados += 1
            monto = float(d.get("total", 0))
            total_recaudado += monto
            _acumular_metodo(desglose_metodos, d.get("metodo_pago"), monto)
            for item in d.get("items", []):
                if item.get("formato_nombre"):
                    conteo_formatos[item["formato_nombre"]] += 1
                if not item.get("es_combo") and not str(item.get("formato_nombre", "")).startswith("Combo:"):
                    for sabor in item.get("sabores_nombres", []):
                        conteo_sabores[sabor] += 1

    return {
        "pedidos": docs,
        "total_recaudado": round(total_recaudado, 2),
        "cantidad_pagados": cantidad_pagados,
        "desglose_metodos": desglose_metodos,
        "top_sabores": conteo_sabores.most_common(3),
        "top_formatos": conteo_formatos.most_common(3),
    }


def anular_pedido(pedido_id, motivo, usuario="admin"):
    if not ObjectId.is_valid(pedido_id):
        return False
    doc = _db()["pedidos"].find_one_and_update(
        {"_id": ObjectId(pedido_id), "estado": "pagado"},
        {
            "$set": {
                "estado": "anulado",
                "motivo_anulacion": motivo.strip(),
                "fecha_anulacion": datetime.now(),
                "anulado_por": usuario,
            }
        },
    )
    if not doc:
        return False
    restaurar_stock(doc.get("items", []))
    return True


def buscar_tickets(numero_ticket="", fecha_str="", estado=""):
    filtro = {"numero_ticket": {"$exists": True}}

    num_limpio = (numero_ticket or "").strip().lstrip("#")
    if num_limpio:
        try:
            filtro["numero_ticket"] = int(num_limpio)
        except ValueError:
            return []

    if estado in ("pagado", "anulado"):
        filtro["estado"] = estado
    else:
        filtro["estado"] = {"$in": ["pagado", "anulado"]}

    if fecha_str:
        try:
            fecha_base = datetime.strptime(fecha_str.strip(), "%Y-%m-%d")
            inicio = fecha_base.replace(hour=0, minute=0, second=0, microsecond=0)
            fin = inicio + timedelta(days=1)
            filtro["fecha_pago"] = {"$gte": inicio, "$lt": fin}
        except ValueError:
            pass

    docs = list(_db()["pedidos"].find(filtro).sort("numero_ticket", -1).limit(50))
    for d in docs:
        d["_id"] = str(d["_id"])
    return docs


def registrar_reimpresion(pedido_id):
    if not ObjectId.is_valid(pedido_id):
        return
    _db()["pedidos"].update_one(
        {"_id": ObjectId(pedido_id), "estado": "pagado"},
        {"$inc": {"reimpresiones": 1}},
    )


def obtener_caja_abierta():
    doc = _db()["cajas"].find_one({"estado": "abierta"}, sort=[("fecha_apertura", -1)])
    if doc:
        doc["_id"] = str(doc["_id"])
    return doc


def abrir_caja(monto_inicial, usuario):
    if obtener_caja_abierta():
        raise ValueError("Ya existe una caja abierta.")
    monto = round(float(monto_inicial), 2)
    if monto < 0:
        raise ValueError("El monto inicial no puede ser negativo.")
    res = _db()["cajas"].insert_one({
        "fecha_apertura": datetime.now(),
        "fecha_cierre": None,
        "monto_inicial": monto,
        "efectivo_esperado": monto,
        "efectivo_contado": None,
        "diferencia": None,
        "desglose_metodos": {"Efectivo": 0.0, "QR": 0.0, "Tarjeta": 0.0},
        "estado": "abierta",
        "usuario_apertura": usuario,
        "usuario_cierre": None,
    })
    return str(res.inserted_id)


def calcular_estado_caja(caja):
    db = _db()
    inicio = caja["fecha_apertura"]
    fin = caja.get("fecha_cierre") or datetime.now()

    filtro_pedidos = {
        "estado": "pagado",
        "$or": [
            {"fecha_pago": {"$gte": inicio, "$lte": fin}},
            {"fecha_pago": {"$exists": False}, "fecha_hora": {"$gte": inicio, "$lte": fin}},
        ],
    }
    pedidos = list(db["pedidos"].find(filtro_pedidos).sort("fecha_hora", -1))

    desglose = {"Efectivo": 0.0, "QR": 0.0, "Tarjeta": 0.0}
    for p in pedidos:
        p["_id"] = str(p["_id"])
        _acumular_metodo(desglose, p.get("metodo_pago"), float(p.get("total", 0)))

    movimientos = list(
        db["movimientos_caja"].find({
            "$or": [
                {"caja_id": str(caja["_id"])},
                {"fecha": {"$gte": inicio, "$lte": fin}},
            ]
        }).sort("fecha", -1)
    )
    ingresos_extra = 0.0
    retiros_extra = 0.0
    for m in movimientos:
        m["_id"] = str(m["_id"])
        monto_m = float(m.get("monto", 0))
        if m.get("tipo") == "ingreso":
            ingresos_extra += monto_m
        elif m.get("tipo") == "retiro":
            retiros_extra += monto_m

    monto_inicial = float(caja.get("monto_inicial", 0))
    efectivo_esperado = round(monto_inicial + desglose["Efectivo"] + ingresos_extra - retiros_extra, 2)

    return {
        "desglose_metodos": desglose,
        "total_ventas": round(sum(desglose.values()), 2),
        "ingresos_extra": round(ingresos_extra, 2),
        "retiros_extra": round(retiros_extra, 2),
        "efectivo_esperado": efectivo_esperado,
        "pedidos": pedidos,
        "movimientos": movimientos,
    }


def cerrar_caja(caja_id, efectivo_contado, usuario):
    db = _db()
    caja = db["cajas"].find_one({"_id": ObjectId(caja_id), "estado": "abierta"})
    if not caja:
        raise ValueError("No se encontró una caja abierta válida.")

    contado = round(float(efectivo_contado), 2)
    if contado < 0:
        raise ValueError("El efectivo contado no puede ser negativo.")

    caja["_id"] = str(caja["_id"])
    ahora = datetime.now()
    caja["fecha_cierre"] = ahora
    estado = calcular_estado_caja(caja)
    esperado = estado["efectivo_esperado"]
    diferencia = round(contado - esperado, 2)

    db["cajas"].update_one(
        {"_id": ObjectId(caja_id)},
        {
            "$set": {
                "fecha_cierre": ahora,
                "efectivo_esperado": esperado,
                "efectivo_contado": contado,
                "diferencia": diferencia,
                "desglose_metodos": estado["desglose_metodos"],
                "estado": "cerrada",
                "usuario_cierre": usuario,
            }
        },
    )
    return diferencia


def listar_cajas_cerradas():
    docs = list(_db()["cajas"].find({"estado": "cerrada"}).sort("fecha_cierre", -1))
    for d in docs:
        d["_id"] = str(d["_id"])
        d.setdefault("desglose_metodos", {"Efectivo": 0.0, "QR": 0.0, "Tarjeta": 0.0})
    return docs


def obtener_detalle_caja(caja_id):
    if not ObjectId.is_valid(caja_id):
        return None
    doc = _db()["cajas"].find_one({"_id": ObjectId(caja_id)})
    if not doc:
        return None
    doc["_id"] = str(doc["_id"])
    estado = calcular_estado_caja(doc)
    return {"caja": doc, "estado": estado}


def obtener_reporte_rango(fecha_inicio_str, fecha_fin_str):
    f_ini = datetime.strptime(fecha_inicio_str, "%Y-%m-%d").replace(hour=0, minute=0, second=0, microsecond=0)
    f_fin = datetime.strptime(fecha_fin_str, "%Y-%m-%d").replace(hour=23, minute=59, second=59, microsecond=999999)

    docs = list(
        _db()["pedidos"]
        .find({"fecha_hora": {"$gte": f_ini, "$lte": f_fin}, "estado": "pagado"})
        .sort("fecha_hora", -1)
    )

    total_recaudado = 0.0
    desglose_metodos = {"Efectivo": 0.0, "QR": 0.0, "Tarjeta": 0.0}
    conteo_sabores = Counter()
    conteo_formatos = Counter()
    conteo_toppings = Counter()

    for d in docs:
        d["_id"] = str(d["_id"])
        monto = float(d.get("total", 0))
        total_recaudado += monto
        _acumular_metodo(desglose_metodos, d.get("metodo_pago"), monto)
        for item in d.get("items", []):
            if item.get("formato_nombre"):
                conteo_formatos[item["formato_nombre"]] += 1
            for sabor in item.get("sabores_nombres", []):
                conteo_sabores[sabor] += 1
            for topping in item.get("toppings_nombres", []):
                conteo_toppings[topping] += 1

    cantidad = len(docs)
    promedio = round(total_recaudado / cantidad, 2) if cantidad > 0 else 0.0

    return {
        "pedidos": docs,
        "total_recaudado": round(total_recaudado, 2),
        "cantidad_pagados": cantidad,
        "promedio_pedido": promedio,
        "ticket_promedio": promedio,
        "desglose_metodos": desglose_metodos,
        "top_sabores": conteo_sabores.most_common(5),
        "top_formatos": conteo_formatos.most_common(5),
        "top_toppings": conteo_toppings.most_common(5),
    }


def registrar_movimiento_caja(tipo, monto, motivo, usuario):
    caja = obtener_caja_abierta()
    if not caja:
        raise ValueError("Debes abrir la caja antes de registrar un movimiento.")

    tipo_limpio = (tipo or "").strip().lower()
    if tipo_limpio not in ("ingreso", "retiro"):
        raise ValueError("El tipo de movimiento debe ser 'ingreso' o 'retiro'.")

    monto_val = round(float(monto), 2)
    if monto_val <= 0:
        raise ValueError("El monto debe ser mayor a 0.")

    motivo_limpio = (motivo or "").strip()
    if not motivo_limpio:
        raise ValueError("Debes ingresar un motivo obligatorio.")

    if tipo_limpio == "retiro":
        estado = calcular_estado_caja(caja)
        if monto_val > estado["efectivo_esperado"]:
            raise ValueError(
                f"Efectivo insuficiente en caja (disponible: Bs {estado['efectivo_esperado']:.2f})."
            )

    res = _db()["movimientos_caja"].insert_one({
        "caja_id": str(caja["_id"]),
        "tipo": tipo_limpio,
        "monto": monto_val,
        "motivo": motivo_limpio,
        "usuario": usuario,
        "fecha": datetime.now(),
    })
    return str(res.inserted_id)


def listar_movimientos_caja(caja_id=None, tipo=None):
    filtro = {}
    if caja_id:
        filtro["caja_id"] = str(caja_id)
    if tipo in ("ingreso", "retiro"):
        filtro["tipo"] = tipo

    docs = list(_db()["movimientos_caja"].find(filtro).sort("fecha", -1))
    total_ingresos = 0.0
    total_retiros = 0.0
    for d in docs:
        d["_id"] = str(d["_id"])
        monto = float(d.get("monto", 0))
        if d.get("tipo") == "ingreso":
            total_ingresos += monto
        elif d.get("tipo") == "retiro":
            total_retiros += monto

    return {
        "movimientos": docs,
        "total_ingresos": round(total_ingresos, 2),
        "total_retiros": round(total_retiros, 2),
        "saldo_neto": round(total_ingresos - total_retiros, 2),
    }


