from datetime import datetime
from bson import ObjectId
from database import dbConnection

ETIQUETAS_DISPONIBLES = [
    "Cremoso",
    "Buena atención",
    "Precio justo",
    "Porción generosa",
    "Sabores naturales",
]


def _db():
    db = dbConnection()
    if db is None:
        raise RuntimeError("No hay conexión con MongoDB (revisa MONGO_URI en .env).")
    return db


def obtener_sabores_activos():
    docs = _db()["sabores"].find({"activo": True}).sort("nombre", 1)
    return [d["nombre"] for d in docs if d.get("nombre")]


def listar_resenas(filtro_estrellas=None):
    col = _db()["resenas"]
    todas = list(col.find({}, {"calificacion": 1}))
    total_general = len(todas)
    if total_general > 0:
        suma = sum(int(r.get("calificacion", 0)) for r in todas)
        promedio = round(suma / total_general, 1)
    else:
        promedio = 0.0

    filtro = {}
    if filtro_estrellas in (1, 2, 3, 4, 5):
        filtro["calificacion"] = filtro_estrellas

    docs = list(col.find(filtro).sort("fecha", -1))
    for d in docs:
        d["_id"] = str(d["_id"])
        d.setdefault("etiquetas", [])
        d.setdefault("respuestas", [])

    return {
        "resenas": docs,
        "total_general": total_general,
        "promedio": promedio,
    }


def crear_resena(autor, calificacion, comentario, sabor_favorito="", etiquetas=None):
    autor_limpio = (autor or "").strip()
    comentario_limpio = (comentario or "").strip()
    if not autor_limpio:
        raise ValueError("Debes ingresar tu nombre.")
    if not comentario_limpio:
        raise ValueError("El comentario no puede estar vacío.")

    try:
        estrellas = int(calificacion)
    except (TypeError, ValueError):
        raise ValueError("La calificación debe ser un número entre 1 y 5.")

    if estrellas < 1 or estrellas > 5:
        raise ValueError("La calificación debe estar entre 1 y 5 estrellas.")

    etiquetas_validas = [e for e in (etiquetas or []) if e in ETIQUETAS_DISPONIBLES]

    doc = {
        "autor": autor_limpio,
        "calificacion": estrellas,
        "sabor_favorito": (sabor_favorito or "").strip(),
        "etiquetas": etiquetas_validas,
        "comentario": comentario_limpio,
        "fecha": datetime.now(),
        "respuestas": [],
    }
    res = _db()["resenas"].insert_one(doc)
    return str(res.inserted_id)


def agregar_respuesta(resena_id, autor, mensaje, es_admin=False):
    if not ObjectId.is_valid(resena_id):
        raise ValueError("Reseña no válida.")

    autor_limpio = (autor or "").strip()
    mensaje_limpio = (mensaje or "").strip()
    if not autor_limpio:
        raise ValueError("Debes ingresar un nombre para responder.")
    if not mensaje_limpio:
        raise ValueError("La respuesta no puede estar vacía.")

    respuesta = {
        "_id": str(ObjectId()),
        "autor": autor_limpio,
        "mensaje": mensaje_limpio,
        "es_admin": bool(es_admin),
        "fecha": datetime.now(),
    }
    resultado = _db()["resenas"].update_one(
        {"_id": ObjectId(resena_id)},
        {"$push": {"respuestas": respuesta}},
    )
    if resultado.matched_count == 0:
        raise ValueError("No se encontró la reseña especificada.")


def eliminar_resena(resena_id):
    if not ObjectId.is_valid(resena_id):
        raise ValueError("Identificador de reseña inválido.")
    _db()["resenas"].delete_one({"_id": ObjectId(resena_id)})


def eliminar_respuesta(resena_id, respuesta_id):
    if not ObjectId.is_valid(resena_id):
        raise ValueError("Identificador de reseña inválido.")
    _db()["resenas"].update_one(
        {"_id": ObjectId(resena_id)},
        {"$pull": {"respuestas": {"_id": respuesta_id}}},
    )