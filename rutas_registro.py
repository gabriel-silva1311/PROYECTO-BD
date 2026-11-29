from bson.objectid import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, render_template, request, redirect, url_for

from database import dbConnection

registro_bp = Blueprint("registro", __name__)

COLECCIONES = ("formatos", "sabores", "toppings")


def _db():
    return dbConnection()


def _existe_nombre(coleccion, nombre):
    """True si ya hay un elemento con ese nombre (sin distinguir mayusculas)."""
    for doc in _db()[coleccion].find({}):
        if doc.get("nombre", "").strip().lower() == nombre.strip().lower():
            return True
    return False


def _volver(error=None, ok=None):
    return redirect(url_for("registro.registro", error=error, ok=ok))


def _numero(valor):
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


# Pantalla de registro: formularios + listados (incluye inactivos)
@registro_bp.route("/registro")
def registro():
    db = _db()
    return render_template(
        "registro.html",
        formatos=list(db["formatos"].find({}).sort("nombre")),
        sabores=list(db["sabores"].find({}).sort([("categoria", 1), ("nombre", 1)])),
        toppings=list(db["toppings"].find({}).sort("nombre")),
        error=request.args.get("error"),
        ok=request.args.get("ok"),
    )


@registro_bp.route("/registro/formatos", methods=["POST"])
def crear_formato():
    nombre = request.form.get("nombre", "").strip()
    precio = _numero(request.form.get("precio"))
    max_sabores = _numero(request.form.get("max_sabores"))

    if not nombre:
        return _volver(error="El nombre del formato es obligatorio.")
    if precio is None or precio < 0:
        return _volver(error="El precio debe ser un número mayor o igual a 0.")
    if max_sabores is None or max_sabores < 1 or int(max_sabores) != max_sabores:
        return _volver(error="La cantidad máxima de sabores debe ser un entero de 1 o más.")
    if _existe_nombre("formatos", nombre):
        return _volver(error=f"Ya existe el formato «{nombre}».")

    _db()["formatos"].insert_one({
        "nombre": nombre, "precio": precio,
        "max_sabores": int(max_sabores), "activo": True,
    })
    return _volver(ok=f"Formato «{nombre}» registrado.")


@registro_bp.route("/registro/sabores", methods=["POST"])
def crear_sabor():
    nombre = request.form.get("nombre", "").strip()
    categoria = request.form.get("categoria", "").strip()

    if not nombre or not categoria:
        return _volver(error="El nombre y la categoría del sabor son obligatorios.")
    if _existe_nombre("sabores", nombre):
        return _volver(error=f"Ya existe el sabor «{nombre}».")

    _db()["sabores"].insert_one({"nombre": nombre, "categoria": categoria, "activo": True})
    return _volver(ok=f"Sabor «{nombre}» registrado.")


@registro_bp.route("/registro/toppings", methods=["POST"])
def crear_topping():
    nombre = request.form.get("nombre", "").strip()
    precio = _numero(request.form.get("precio"))

    if not nombre:
        return _volver(error="El nombre del topping es obligatorio.")
    if precio is None or precio < 0:
        return _volver(error="El precio debe ser un número mayor o igual a 0.")
    if _existe_nombre("toppings", nombre):
        return _volver(error=f"Ya existe el topping «{nombre}».")

    _db()["toppings"].insert_one({"nombre": nombre, "precio": precio, "activo": True})
    return _volver(ok=f"Topping «{nombre}» registrado.")


# Activar / desactivar con un clic
@registro_bp.route("/registro/<coleccion>/<id>/toggle", methods=["POST"])
def toggle(coleccion, id):
    if coleccion not in COLECCIONES:
        return _volver(error="Colección no válida.")
    try:
        oid = ObjectId(id)
    except (InvalidId, TypeError):
        return _volver(error="Identificador no válido.")

    col = _db()[coleccion]
    doc = col.find_one({"_id": oid})
    if doc:
        col.update_one({"_id": oid}, {"$set": {"activo": not doc.get("activo", True)}})
    return redirect(url_for("registro.registro"))


@registro_bp.route("/registro/<coleccion>/<id>/eliminar", methods=["POST"])
def eliminar(coleccion, id):
    if coleccion not in COLECCIONES:
        return _volver(error="Colección no válida.")
    try:
        oid = ObjectId(id)
    except (InvalidId, TypeError):
        return _volver(error="Identificador no válido.")

    _db()[coleccion].delete_one({"_id": oid})
    return _volver(ok="Elemento eliminado.")
