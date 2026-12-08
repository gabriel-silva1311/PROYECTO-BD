from bson import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash
from database import dbConnection

ROLES = ("admin", "vendedor")
MIN_PASSWORD = 8


def _db():
    db = dbConnection()
    if db is None:
        raise RuntimeError("No hay conexión con MongoDB.")
    return db


def _activo(u):
    # Los usuarios antiguos no tienen el campo "activo": se consideran activos.
    return u.get("activo", True)


def listar_usuarios():
    docs = list(_db()["usuarios"].find({}).sort("username", 1))
    for d in docs:
        d["_id"] = str(d["_id"])
        d["activo"] = _activo(d)
    return docs


def _validar_password(password):
    if len(password) < MIN_PASSWORD:
        raise ValueError(f"La contraseña debe tener al menos {MIN_PASSWORD} caracteres.")


def crear_usuario(nombre, username, password, rol):
    nombre, username = (nombre or "").strip(), (username or "").strip()
    if not nombre or not username or not password:
        raise ValueError("Nombre, usuario y contraseña son obligatorios.")
    if rol not in ROLES:
        raise ValueError("El rol debe ser administrador o vendedor.")
    _validar_password(password)

    col = _db()["usuarios"]
    if col.find_one({"username": username}):
        raise ValueError(f"El nombre de usuario «{username}» ya existe.")

    col.insert_one({
        "username": username,
        "nombre": nombre,
        "rol": rol,
        "password": generate_password_hash(password),
        "activo": True,
    })


def _obtener(usuario_id):
    if not ObjectId.is_valid(usuario_id):
        raise ValueError("Usuario no encontrado.")
    u = _db()["usuarios"].find_one({"_id": ObjectId(usuario_id)})
    if not u:
        raise ValueError("Usuario no encontrado.")
    return u


def desactivar_usuario(usuario_id):
    """Desactiva (no borra) una cuenta. Nunca deja al sistema sin administrador activo."""
    col = _db()["usuarios"]
    u = _obtener(usuario_id)
    if not _activo(u):
        raise ValueError("Ese usuario ya está desactivado.")
    if u["rol"] == "admin":
        otros = col.count_documents(
            {"rol": "admin", "activo": {"$ne": False}, "_id": {"$ne": u["_id"]}}
        )
        if otros == 0:
            raise ValueError("No se puede desactivar al último administrador activo.")
    col.update_one({"_id": u["_id"]}, {"$set": {"activo": False}})
    return u["username"]


def reactivar_usuario(usuario_id):
    u = _obtener(usuario_id)
    _db()["usuarios"].update_one({"_id": u["_id"]}, {"$set": {"activo": True}})
    return u["username"]


def cambiar_password_de(usuario_id, nueva):
    """Cambio hecho por un administrador (no pide la contraseña actual)."""
    _validar_password(nueva)
    u = _obtener(usuario_id)
    _db()["usuarios"].update_one(
        {"_id": u["_id"]}, {"$set": {"password": generate_password_hash(nueva)}}
    )
    return u["username"]


def cambiar_password_propia(username, actual, nueva, confirmacion):
    u = _db()["usuarios"].find_one({"username": username})
    if not u or not check_password_hash(u["password"], actual or ""):
        raise ValueError("La contraseña actual no es correcta.")
    if nueva != confirmacion:
        raise ValueError("La nueva contraseña y su confirmación no coinciden.")
    _validar_password(nueva)
    _db()["usuarios"].update_one(
        {"_id": u["_id"]}, {"$set": {"password": generate_password_hash(nueva)}}
    )
