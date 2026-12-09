import re
from datetime import datetime
from bson import ObjectId
from database import dbConnection

UNIDADES_VALIDAS = ("kg", "litros", "unidades", "gramos", "ml")


def _db():
    db = dbConnection()
    if db is None:
        raise RuntimeError("No hay conexión con MongoDB (revisa MONGO_URI en .env).")
    return db


def listar_insumos(solo_bajo_minimo=False):
    docs = list(_db()["insumos"].find({}).sort("nombre", 1))
    resultado = []
    alertas = 0

    for d in docs:
        d["_id"] = str(d["_id"])
        stock_actual = round(float(d.get("stock_actual", 0)), 2)
        stock_minimo = round(float(d.get("stock_minimo", 0)), 2)
        d["stock_actual"] = stock_actual
        d["stock_minimo"] = stock_minimo
        d["bajo_minimo"] = stock_actual <= stock_minimo
        if d["bajo_minimo"]:
            alertas += 1
        if not solo_bajo_minimo or d["bajo_minimo"]:
            resultado.append(d)

    return {"insumos": resultado, "alertas": alertas}


def contar_alertas_stock():
    try:
        db = _db()
        return sum(
            1
            for d in db["insumos"].find({}, {"stock_actual": 1, "stock_minimo": 1})
            if float(d.get("stock_actual", 0)) <= float(d.get("stock_minimo", 0))
        )
    except Exception:
        return 0


def crear_insumo(nombre, unidad, stock_actual, stock_minimo):
    nombre_limpio = (nombre or "").strip()
    if not nombre_limpio:
        raise ValueError("El nombre del insumo es obligatorio.")
    if unidad not in UNIDADES_VALIDAS:
        raise ValueError("Unidad de medida inválida.")

    actual = round(float(stock_actual), 2)
    minimo = round(float(stock_minimo), 2)
    if actual < 0 or minimo < 0:
        raise ValueError("El stock actual y el stock mínimo no pueden ser negativos.")

    col = _db()["insumos"]
    if col.find_one({"nombre": {"$regex": f"^{re.escape(nombre_limpio)}$", "$options": "i"}}):
        raise ValueError(f"Ya existe un insumo llamado '{nombre_limpio}'.")

    col.insert_one({
        "nombre": nombre_limpio,
        "unidad": unidad,
        "stock_actual": actual,
        "stock_minimo": minimo,
        "ultima_actualizacion": datetime.now(),
    })


def actualizar_insumo(insumo_id, nombre, unidad, stock_actual, stock_minimo):
    if not ObjectId.is_valid(insumo_id):
        raise ValueError("Insumo no válido.")
    nombre_limpio = (nombre or "").strip()
    if not nombre_limpio:
        raise ValueError("El nombre del insumo es obligatorio.")
    if unidad not in UNIDADES_VALIDAS:
        raise ValueError("Unidad de medida inválida.")

    actual = round(float(stock_actual), 2)
    minimo = round(float(stock_minimo), 2)
    if actual < 0 or minimo < 0:
        raise ValueError("El stock no puede ser negativo.")

    col = _db()["insumos"]
    duplicado = col.find_one({
        "_id": {"$ne": ObjectId(insumo_id)},
        "nombre": {"$regex": f"^{re.escape(nombre_limpio)}$", "$options": "i"},
    })
    if duplicado:
        raise ValueError(f"Ya existe otro insumo llamado '{nombre_limpio}'.")

    col.update_one(
        {"_id": ObjectId(insumo_id)},
        {
            "$set": {
                "nombre": nombre_limpio,
                "unidad": unidad,
                "stock_actual": actual,
                "stock_minimo": minimo,
                "ultima_actualizacion": datetime.now(),
            }
        },
    )


def ajustar_stock_insumo(insumo_id, operacion, cantidad):
    if not ObjectId.is_valid(insumo_id):
        raise ValueError("Insumo no válido.")
    cant = round(float(cantidad), 2)
    if cant <= 0:
        raise ValueError("La cantidad debe ser mayor a 0.")

    col = _db()["insumos"]
    doc = col.find_one({"_id": ObjectId(insumo_id)})
    if not doc:
        raise ValueError("Insumo no encontrado.")

    actual = float(doc.get("stock_actual", 0))
    if operacion == "entrada":
        nuevo_stock = round(actual + cant, 2)
    elif operacion == "salida":
        if cant > actual:
            raise ValueError(f"Stock insuficiente (disponible: {actual} {doc.get('unidad', '')}).")
        nuevo_stock = round(actual - cant, 2)
    else:
        raise ValueError("Operación inválida.")

    col.update_one(
        {"_id": ObjectId(insumo_id)},
        {"$set": {"stock_actual": nuevo_stock, "ultima_actualizacion": datetime.now()}},
    )


def eliminar_insumo(insumo_id):
    if not ObjectId.is_valid(insumo_id):
        raise ValueError("Insumo no válido.")
    _db()["insumos"].delete_one({"_id": ObjectId(insumo_id)})