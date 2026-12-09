from database import dbConnection


def _db():
    db = dbConnection()
    if db is None:
        raise RuntimeError("No hay conexión con la base de datos (revisa MONGO_URI en .env)")
    return db


def _listar(coleccion, solo_activos):
    filtro = {"activo": {"$ne": False}} if solo_activos else {}
    docs = list(_db()[coleccion].find(filtro))
    for d in docs:
        d["_id"] = str(d["_id"])  # ObjectId a texto
    return docs


def obtener_formatos(solo_activos=True):
    return _listar("formatos", solo_activos)


def obtener_sabores(solo_activos=True):
    return _listar("sabores", solo_activos)


def obtener_toppings(solo_activos=True):
    return _listar("toppings", solo_activos)


def guardar_pedido(documento):
    resultado = _db()["pedidos"].insert_one(documento)
    return str(resultado.inserted_id)