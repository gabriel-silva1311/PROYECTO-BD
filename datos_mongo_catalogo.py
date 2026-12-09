from bson import ObjectId
from database import dbConnection

COLECCIONES_VALIDAS = ("formatos", "sabores", "toppings")
IMAGEN_DEFECTO = "/static/uploads/default.svg"


def _db():
    db = dbConnection()
    if db is None:
        raise RuntimeError("No hay conexión con MongoDB (revisa MONGO_URI en .env).")
    return db


def listar_catalogo(coleccion="", busqueda="", categoria="", precio_min=None, precio_max=None):
    db = _db()
    colecciones = [coleccion] if coleccion in COLECCIONES_VALIDAS else list(COLECCIONES_VALIDAS)

    filtro = {}
    if busqueda:
        filtro["nombre"] = {"$regex": busqueda, "$options": "i"}
    if categoria:
        filtro["categoria"] = categoria
    if precio_min is not None or precio_max is not None:
        rango = {}
        if precio_min is not None:
            rango["$gte"] = float(precio_min)
        if precio_max is not None:
            rango["$lte"] = float(precio_max)
        filtro["precio"] = rango

    resultados = []
    for col in colecciones:
        for doc in db[col].find(filtro):
            doc["_id"] = str(doc["_id"])
            doc["coleccion"] = col
            doc.setdefault("precio", 0.0)
            doc.setdefault("stock", 0)
            doc.setdefault("descripcion", "")
            doc.setdefault("categoria", col.capitalize())
            doc.setdefault("imagen", IMAGEN_DEFECTO)
            doc.setdefault("activo", True)
            resultados.append(doc)
    return resultados


def obtener_categorias():
    db = _db()
    cats = set()
    for col in COLECCIONES_VALIDAS:
        for c in db[col].distinct("categoria"):
            if c:
                cats.add(c)
    return sorted(cats)


def obtener_item(coleccion, item_id):
    if coleccion not in COLECCIONES_VALIDAS:
        return None
    doc = _db()[coleccion].find_one({"_id": ObjectId(item_id)})
    if not doc:
        return None
    doc["_id"] = str(doc["_id"])
    doc["coleccion"] = coleccion
    doc.setdefault("precio", 0.0)
    doc.setdefault("stock", 0)
    doc.setdefault("descripcion", "")
    doc.setdefault("categoria", coleccion.capitalize())
    doc.setdefault("imagen", IMAGEN_DEFECTO)
    doc.setdefault("activo", True)
    return doc


def crear_item(coleccion, datos):
    if coleccion not in COLECCIONES_VALIDAS:
        raise ValueError("Tipo de producto inválido.")
    res = _db()[coleccion].insert_one(datos)
    return str(res.inserted_id)


def actualizar_item(coleccion, item_id, datos):
    if coleccion not in COLECCIONES_VALIDAS:
        raise ValueError("Tipo de producto inválido.")
    _db()[coleccion].update_one({"_id": ObjectId(item_id)}, {"$set": datos})


def eliminar_item(coleccion, item_id):
    if coleccion not in COLECCIONES_VALIDAS:
        raise ValueError("Tipo de producto inválido.")
    _db()[coleccion].delete_one({"_id": ObjectId(item_id)})


def alternar_activo(coleccion, item_id):
    if coleccion not in COLECCIONES_VALIDAS:
        return
    col = _db()[coleccion]
    doc = col.find_one({"_id": ObjectId(item_id)})
    if doc:
        nuevo_estado = not bool(doc.get("activo", True))
        col.update_one({"_id": ObjectId(item_id)}, {"$set": {"activo": nuevo_estado}})

def obtener_producto_por_id(item_id):
    if not ObjectId.is_valid(item_id):
        return None
    for col in COLECCIONES_VALIDAS:
        doc = _db()[col].find_one({"_id": ObjectId(item_id)})
        if doc:
            doc["_id"] = str(doc["_id"])
            doc["coleccion"] = col
            doc.setdefault("precio", 0.0)
            doc.setdefault("stock", 0)
            doc.setdefault("descripcion", "")
            doc.setdefault("categoria", col.capitalize())
            doc.setdefault("imagen", IMAGEN_DEFECTO)
            doc.setdefault("activo", True)
            return doc
    return None


def actualizar_producto_por_id(item_id, datos):
    prod = obtener_producto_por_id(item_id)
    if not prod:
        raise ValueError("Producto no encontrado.")
    _db()[prod["coleccion"]].update_one({"_id": ObjectId(item_id)}, {"$set": datos})


def eliminar_producto_por_id(item_id):
    prod = obtener_producto_por_id(item_id)
    if not prod:
        raise ValueError("Producto no encontrado.")
    _db()[prod["coleccion"]].delete_one({"_id": ObjectId(item_id)})


def alternar_activo_por_id(item_id):
    prod = obtener_producto_por_id(item_id)
    if prod:
        nuevo_estado = not bool(prod.get("activo", True))
        _db()[prod["coleccion"]].update_one(
            {"_id": ObjectId(item_id)}, {"$set": {"activo": nuevo_estado}}
        )

def sembrar_datos_iniciales():
    db = _db()
    if db["formatos"].count_documents({}) == 0:
        db["formatos"].insert_many([
            {"nombre": "Cono simple", "descripcion": "Barquillo crocante de 1 bola", "precio": 8.0, "stock": 50, "categoria": "Formatos", "max_sabores": 1, "imagen": IMAGEN_DEFECTO, "activo": True},
            {"nombre": "Vaso doble", "descripcion": "Vaso térmico de 2 bolas", "precio": 15.0, "stock": 40, "categoria": "Formatos", "max_sabores": 2, "imagen": IMAGEN_DEFECTO, "activo": True},
            {"nombre": "Pote 1/2 kg", "descripcion": "Envase familiar hasta 3 sabores", "precio": 45.0, "stock": 20, "categoria": "Formatos", "max_sabores": 3, "imagen": IMAGEN_DEFECTO, "activo": True},
        ])
    if db["sabores"].count_documents({}) == 0:
        db["sabores"].insert_many([
            {"nombre": "Vainilla", "descripcion": "Crema clásica de vainilla", "precio": 0.0, "stock": 30, "categoria": "Cremas", "imagen": IMAGEN_DEFECTO, "activo": True},
            {"nombre": "Chocolate", "descripcion": "Cacao artesanal", "precio": 0.0, "stock": 30, "categoria": "Cremas", "imagen": IMAGEN_DEFECTO, "activo": True},
            {"nombre": "Limón", "descripcion": "Refrescante sorbete natural", "precio": 0.0, "stock": 25, "categoria": "Al agua", "imagen": IMAGEN_DEFECTO, "activo": True},
            {"nombre": "Frutilla", "descripcion": "Fruta natural seleccionada", "precio": 0.0, "stock": 25, "categoria": "Al agua", "imagen": IMAGEN_DEFECTO, "activo": True},
            {"nombre": "Dulce de leche", "descripcion": "Con veta de manjar", "precio": 0.0, "stock": 20, "categoria": "Premium", "imagen": IMAGEN_DEFECTO, "activo": True},
        ])
    if db["toppings"].count_documents({}) == 0:
        db["toppings"].insert_many([
            {"nombre": "Chispas de chocolate", "descripcion": "Grageas crocantes", "precio": 3.0, "stock": 60, "categoria": "Toppings", "imagen": IMAGEN_DEFECTO, "activo": True},
            {"nombre": "Salsa de frutilla", "descripcion": "Jalea dulce", "precio": 2.0, "stock": 50, "categoria": "Toppings", "imagen": IMAGEN_DEFECTO, "activo": True},
            {"nombre": "Maní picado", "descripcion": "Tostado y troceado", "precio": 2.5, "stock": 40, "categoria": "Toppings", "imagen": IMAGEN_DEFECTO, "activo": True},
        ])