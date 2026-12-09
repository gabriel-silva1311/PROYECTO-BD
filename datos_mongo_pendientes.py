from datetime import datetime
from bson import ObjectId
from database import dbConnection
from datos_recibidos_mongo_pedidos import restaurar_stock


def _db():
    db = dbConnection()
    if db is None:
        raise RuntimeError("No hay conexión con MongoDB.")
    return db


def listar_pendientes():
    """Pedidos pendientes de cobro, del más reciente al más antiguo."""
    docs = list(_db()["pedidos"].find({"estado": "pendiente"}).sort("fecha_hora", -1))
    for d in docs:
        d["_id"] = str(d["_id"])
    return docs


def cancelar_pendiente(pedido_id, motivo):
    """Marca como 'cancelado' un pedido PENDIENTE (no se borra).

    El filtro estado='pendiente' garantiza que un pedido pagado
    (o ya anulado/cancelado) nunca se pueda cancelar desde aquí.
    Devuelve True si se canceló.
    """
    if not ObjectId.is_valid(pedido_id):
        return False
    doc = _db()["pedidos"].find_one_and_update(
        {"_id": ObjectId(pedido_id), "estado": "pendiente"},
        {
            "$set": {
                "estado": "cancelado",
                "motivo_cancelacion": motivo.strip(),
                "fecha_cancelacion": datetime.now(),
            }
        },
    )
    if not doc:
        return False
    restaurar_stock(doc.get("items", []))
    return True


def obtener_estado(pedido_id):
    if not ObjectId.is_valid(pedido_id):
        return None
    doc = _db()["pedidos"].find_one({"_id": ObjectId(pedido_id)}, {"estado": 1})
    return doc.get("estado") if doc else None
