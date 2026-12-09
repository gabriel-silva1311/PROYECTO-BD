from datetime import date, datetime
from bson import ObjectId
from database import dbConnection

TIPOS_VALIDOS = ("combo", "descuento")


def _db():
    db = dbConnection()
    if db is None:
        raise RuntimeError("No hay conexión con MongoDB (revisa MONGO_URI en .env).")
    return db


def _parsear_fecha(valor):
    txt = (valor or "").strip()
    if not txt:
        return None
    try:
        return datetime.strptime(txt, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Formato de fecha inválido (usa AAAA-MM-DD).")


def _evaluar_vigencia(doc, hoy):
    activo = bool(doc.get("activo", True))
    f_ini_str = doc.get("fecha_inicio", "")
    f_fin_str = doc.get("fecha_fin", "")

    f_ini = datetime.strptime(f_ini_str, "%Y-%m-%d").date() if f_ini_str else None
    f_fin = datetime.strptime(f_fin_str, "%Y-%m-%d").date() if f_fin_str else None

    if not activo:
        return False, "Inactiva"
    if f_ini and hoy < f_ini:
        return False, "Programada"
    if f_fin and hoy > f_fin:
        return False, "Vencida"
    return True, "Vigente"


def listar_promociones(solo_vigentes=False):
    hoy = date.today()
    docs = list(_db()["promociones"].find({}).sort("creado_en", -1))
    resultado = []

    for d in docs:
        d["_id"] = str(d["_id"])
        d.setdefault("tipo", "combo")
        d.setdefault("precio_combo", 0.0)
        d.setdefault("porcentaje", 0.0)
        d.setdefault("monto_minimo", 0.0)
        d.setdefault("fecha_inicio", "")
        d.setdefault("fecha_fin", "")
        vigente, etiqueta = _evaluar_vigencia(d, hoy)
        d["vigente"] = vigente
        d["estado_etiqueta"] = etiqueta

        if not solo_vigentes or vigente:
            resultado.append(d)

    return resultado


def obtener_promocion_vigente(promo_id):
    if not ObjectId.is_valid(promo_id):
        return None
    doc = _db()["promociones"].find_one({"_id": ObjectId(promo_id)})
    if not doc:
        return None
    doc["_id"] = str(doc["_id"])
    vigente, _ = _evaluar_vigencia(doc, date.today())
    return doc if vigente else None


def crear_promocion(titulo, descripcion, tipo, precio_combo, porcentaje, monto_minimo, fecha_inicio, fecha_fin, activo):
    titulo_limpio = (titulo or "").strip()
    desc_limpia = (descripcion or "").strip()
    if not titulo_limpio:
        raise ValueError("El título de la promoción o combo es obligatorio.")
    if tipo not in TIPOS_VALIDOS:
        raise ValueError("Tipo de promoción inválido.")

    f_ini = _parsear_fecha(fecha_inicio)
    f_fin = _parsear_fecha(fecha_fin)
    if f_ini and f_fin and f_fin < f_ini:
        raise ValueError("La fecha de fin no puede ser anterior a la fecha de inicio.")

    precio_val = round(float(precio_combo or 0), 2)
    porc_val = round(float(porcentaje or 0), 2)
    minimo_val = round(float(monto_minimo or 0), 2)

    if tipo == "combo" and precio_val <= 0:
        raise ValueError("El precio del combo debe ser mayor a Bs 0.00.")
    if tipo == "descuento" and (porc_val <= 0 or porc_val > 100):
        raise ValueError("El porcentaje de descuento debe estar entre 1% y 100%.")
    if minimo_val < 0:
        raise ValueError("El monto mínimo no puede ser negativo.")

    _db()["promociones"].insert_one({
        "titulo": titulo_limpio,
        "descripcion": desc_limpia,
        "tipo": tipo,
        "precio_combo": precio_val if tipo == "combo" else 0.0,
        "porcentaje": porc_val if tipo == "descuento" else 0.0,
        "monto_minimo": minimo_val if tipo == "descuento" else 0.0,
        "fecha_inicio": f_ini.isoformat() if f_ini else "",
        "fecha_fin": f_fin.isoformat() if f_fin else "",
        "activo": bool(activo),
        "creado_en": datetime.now(),
    })


def actualizar_promocion(promo_id, titulo, descripcion, tipo, precio_combo, porcentaje, monto_minimo, fecha_inicio, fecha_fin, activo):
    if not ObjectId.is_valid(promo_id):
        raise ValueError("Promoción no válida.")
    titulo_limpio = (titulo or "").strip()
    if not titulo_limpio:
        raise ValueError("El título es obligatorio.")
    if tipo not in TIPOS_VALIDOS:
        raise ValueError("Tipo de promoción inválido.")

    f_ini = _parsear_fecha(fecha_inicio)
    f_fin = _parsear_fecha(fecha_fin)
    if f_ini and f_fin and f_fin < f_ini:
        raise ValueError("La fecha de fin no puede ser anterior a la fecha de inicio.")

    precio_val = round(float(precio_combo or 0), 2)
    porc_val = round(float(porcentaje or 0), 2)
    minimo_val = round(float(monto_minimo or 0), 2)

    if tipo == "combo" and precio_val <= 0:
        raise ValueError("El precio del combo debe ser mayor a Bs 0.00.")
    if tipo == "descuento" and (porc_val <= 0 or porc_val > 100):
        raise ValueError("El porcentaje de descuento debe estar entre 1% y 100%.")

    _db()["promociones"].update_one(
        {"_id": ObjectId(promo_id)},
        {
            "$set": {
                "titulo": titulo_limpio,
                "descripcion": (descripcion or "").strip(),
                "tipo": tipo,
                "precio_combo": precio_val if tipo == "combo" else 0.0,
                "porcentaje": porc_val if tipo == "descuento" else 0.0,
                "monto_minimo": minimo_val if tipo == "descuento" else 0.0,
                "fecha_inicio": f_ini.isoformat() if f_ini else "",
                "fecha_fin": f_fin.isoformat() if f_fin else "",
                "activo": bool(activo),
            }
        },
    )


def alternar_promocion(promo_id):
    if not ObjectId.is_valid(promo_id):
        return
    col = _db()["promociones"]
    doc = col.find_one({"_id": ObjectId(promo_id)})
    if doc:
        col.update_one({"_id": ObjectId(promo_id)}, {"$set": {"activo": not bool(doc.get("activo", True))}})


def eliminar_promocion(promo_id):
    if not ObjectId.is_valid(promo_id):
        raise ValueError("Promoción no válida.")
    _db()["promociones"].delete_one({"_id": ObjectId(promo_id)})