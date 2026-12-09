from collections import Counter
from bson import ObjectId
from database import dbConnection


def _db():
    db = dbConnection()
    if db is None:
        raise RuntimeError("No hay conexión con la base de datos (revisa MONGO_URI en .env)")
    return db

def _listar(coleccion, solo_activos):
    filtro = {"activo": {"$ne": False}, "stock": {"$gt": 0}} if solo_activos else {}
    docs = list(_db()[coleccion].find(filtro))
    for d in docs:
        d["_id"] = str(d["_id"])
    return docs
    docs = list(_db()[coleccion].find(filtro))
    for d in docs:
        d["_id"] = str(d["_id"])
    return docs


def obtener_formatos(solo_activos=True):
    return _listar("formatos", solo_activos)


def obtener_sabores(solo_activos=True):
    return _listar("sabores", solo_activos)


def obtener_toppings(solo_activos=True):
    return _listar("toppings", solo_activos)


def _acumular_consumo(items):
    consumo = {"formatos": Counter(), "sabores": Counter(), "toppings": Counter()}
    for item in items:
        if item.get("formato_id"):
            consumo["formatos"][str(item["formato_id"])] += 1
        for sid in item.get("sabores_ids", []):
            consumo["sabores"][str(sid)] += 1
        for tid in item.get("toppings_ids", []):
            consumo["toppings"][str(tid)] += 1
    return consumo


def verificar_y_descontar_stock(items):
    db = _db()
    consumo = _acumular_consumo(items)

    for col, ids_cant in consumo.items():
        for prod_id, cant in ids_cant.items():
            if not ObjectId.is_valid(prod_id):
                continue
            doc = db[col].find_one({"_id": ObjectId(prod_id)})
            if not doc or not doc.get("activo", True):
                raise ValueError("Uno de los productos del pedido ya no está disponible.")
            stock_disp = int(doc.get("stock", 0))
            if stock_disp < cant:
                raise ValueError(
                    f"Stock insuficiente para '{doc.get('nombre', 'producto')}' (disponible: {stock_disp}, solicitado: {cant})."
                )

    for col, ids_cant in consumo.items():
        for prod_id, cant in ids_cant.items():
            if not ObjectId.is_valid(prod_id):
                continue
            doc = db[col].find_one({"_id": ObjectId(prod_id)})
            if not doc:
                continue
            nuevo_stock = max(0, int(doc.get("stock", 0)) - cant)
            cambios = {"stock": nuevo_stock}
            if nuevo_stock == 0:
                cambios["activo"] = False
            db[col].update_one({"_id": ObjectId(prod_id)}, {"$set": cambios})


def restaurar_stock(items):
    db = _db()
    consumo = _acumular_consumo(items)
    for col, ids_cant in consumo.items():
        for prod_id, cant in ids_cant.items():
            if not ObjectId.is_valid(prod_id):
                continue
            doc = db[col].find_one({"_id": ObjectId(prod_id)})
            if not doc:
                continue
            stock_anterior = int(doc.get("stock", 0))
            nuevo_stock = stock_anterior + cant
            cambios = {"stock": nuevo_stock}
            if stock_anterior == 0 and nuevo_stock > 0:
                cambios["activo"] = True
            db[col].update_one({"_id": ObjectId(prod_id)}, {"$set": cambios})


def guardar_pedido(documento):
    verificar_y_descontar_stock(documento.get("items", []))
    resultado = _db()["pedidos"].insert_one(documento)
    return str(resultado.inserted_id)