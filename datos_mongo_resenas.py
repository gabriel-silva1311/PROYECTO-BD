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

    pipeline_resumen = [
        {
            "$group": {
                "_id": None,
                "total_general": {"$sum": 1},
                "promedio": {"$avg": "$calificacion"},
            }
        }
    ]
    resumen = list(col.aggregate(pipeline_resumen))
    if resumen:
        total_general = int(resumen[0].get("total_general", 0))
        promedio = round(float(resumen[0].get("promedio") or 0.0), 1)
    else:
        total_general = 0
        promedio = 0.0

    filtro = {}
    if filtro_estrellas in (1, 2, 3, 4, 5):
        filtro["calificacion"] = filtro_estrellas

    docs = list(col.find(filtro).sort("fecha", -1))
    for d in docs:
        d["_id"] = str(d["_id"])
        d.setdefault("etiquetas", [])
        d.setdefault("respuestas", [])
        for r in d["respuestas"]:
            r.setdefault("rol", "admin" if r.get("es_admin") else "cliente")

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
    if len(autor_limpio) > 80:
        raise ValueError("El nombre del autor no puede superar los 80 caracteres.")
    if not comentario_limpio:
        raise ValueError("El comentario no puede estar vacío.")
    if len(comentario_limpio) > 500:
        raise ValueError("El comentario no puede superar los 500 caracteres.")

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


def agregar_respuesta(resena_id, autor, mensaje, es_admin=False, rol=None):
    if not ObjectId.is_valid(resena_id):
        raise ValueError("Reseña no válida.")

    autor_limpio = (autor or "").strip()
    mensaje_limpio = (mensaje or "").strip()
    if not autor_limpio:
        raise ValueError("Debes ingresar un nombre para responder.")
    if len(autor_limpio) > 80:
        raise ValueError("El nombre no puede superar los 80 caracteres.")
    if not mensaje_limpio:
        raise ValueError("La respuesta no puede estar vacía.")
    if len(mensaje_limpio) > 400:
        raise ValueError("La respuesta no puede superar los 400 caracteres.")

    rol_final = (rol or "").strip().lower() or ("admin" if es_admin else "cliente")

    respuesta = {
        "_id": str(ObjectId()),
        "autor": autor_limpio,
        "mensaje": mensaje_limpio,
        "rol": rol_final,
        "es_admin": bool(es_admin or rol_final == "admin"),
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
    resultado = _db()["resenas"].delete_one({"_id": ObjectId(resena_id)})
    if resultado.deleted_count == 0:
        raise ValueError("No se encontró la reseña a eliminar.")


def eliminar_respuesta(resena_id, respuesta_id):
    if not ObjectId.is_valid(resena_id):
        raise ValueError("Identificador de reseña inválido.")
    if not (respuesta_id or "").strip():
        raise ValueError("Identificador de respuesta inválido.")
    resultado = _db()["resenas"].update_one(
        {"_id": ObjectId(resena_id)},
        {"$pull": {"respuestas": {"_id": respuesta_id}}},
    )
    if resultado.modified_count == 0:
        raise ValueError("No se encontró la respuesta especificada en el hilo.")