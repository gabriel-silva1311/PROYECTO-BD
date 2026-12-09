from flask import Blueprint, render_template, request, redirect, url_for, session
import datos_recibidos_mongo_pedidos as datos
import datos_mongo_promociones as datos_promos
from models.pedidos import Pedido
from rutas_auth import requiere_login

pedido_bp = Blueprint("pedido", __name__)

def _catalogo():
    return {
        "formatos": {str(f["_id"]): f for f in datos.obtener_formatos(solo_activos=True)},
        "sabores": {str(s["_id"]): s for s in datos.obtener_sabores(solo_activos=True)},
        "toppings": {str(t["_id"]): t for t in datos.obtener_toppings(solo_activos=True)},
    }


def _borrador():
    b = session.get("borrador") or {}
    return {
        "formato_id": b.get("formato_id", ""),
        "sabores": list(b.get("sabores", [])),
        "toppings": list(b.get("toppings", [])),
    }


def _guardar_borrador(b):
    session["borrador"] = b


def _error(texto):
    session["error_pedido"] = texto


def _precio_item(formato, toppings_ids, cat):
    if not formato:
        return 0.0
    extra = sum(float(cat["toppings"][t].get("precio", 0)) for t in toppings_ids if t in cat["toppings"])
    return round(float(formato.get("precio", 0)) + extra, 2)


def _calcular_totales_pedido(items):
    subtotal = round(sum(float(item["subtotal"]) for item in items), 2)
    promo_id = session.get("promocion_pedido_id", "")
    promo = datos_promos.obtener_promocion_vigente(promo_id) if promo_id else None

    if not promo or promo.get("tipo") != "descuento":
        session.pop("promocion_pedido_id", None)
        return subtotal, 0.0, subtotal, None

    minimo = float(promo.get("monto_minimo", 0))
    if subtotal < minimo:
        return subtotal, 0.0, subtotal, None

    porc = float(promo.get("porcentaje", 0))
    descuento = round(subtotal * (porc / 100.0), 2)
    total = round(max(0.0, subtotal - descuento), 2)
    return subtotal, descuento, total, promo


@pedido_bp.route("/pedido", methods=["GET"])
@requiere_login
def vista_pedido():
    cat = _catalogo()
    b = _borrador()

    formato_actual = cat["formatos"].get(b["formato_id"])
    sabores_sel = [i for i in b["sabores"] if i in cat["sabores"]]
    toppings_sel = [i for i in b["toppings"] if i in cat["toppings"]]
    max_sabores = int(formato_actual.get("max_sabores", 1)) if formato_actual else 0

    grupos = {}
    for s in cat["sabores"].values():
        grupos.setdefault(s.get("categoria") or "Sin categoría", []).append(s)

    promos_vigentes = datos_promos.listar_promociones(solo_vigentes=True)
    combos = [p for p in promos_vigentes if p.get("tipo") == "combo"]
    descuentos = [p for p in promos_vigentes if p.get("tipo") == "descuento"]

    items = session.get("items_pedido", [])
    subtotal, descuento, total, promo_aplicada = _calcular_totales_pedido(items)

    return render_template(
        "pedidos.html",
        formatos=list(cat["formatos"].values()),
        grupos=grupos,
        toppings=list(cat["toppings"].values()),
        combos=combos,
        descuentos=descuentos,
        promo_aplicada=promo_aplicada,
        formato_actual=formato_actual,
        sabores_sel=[str(i) for i in sabores_sel],
        toppings_sel=[str(i) for i in toppings_sel],
        max_sabores=max_sabores,
        precio_item=_precio_item(formato_actual, toppings_sel, cat),
        items=items,
        subtotal=subtotal,
        descuento=descuento,
        total=total,
        error=session.pop("error_pedido", None),
        mensaje=session.pop("mensaje_pedido", None),
    )


@pedido_bp.route("/pedido/seleccionar-formato", methods=["POST"])
@requiere_login
def seleccionar_formato():
    cat = _catalogo()
    formato_id = request.form.get("formato_id", "").strip()
    formato = cat["formatos"].get(formato_id)
    if not formato:
        _error("Ese formato no existe o no está activo.")
        return redirect(url_for("pedido.vista_pedido"))
    b = _borrador()
    b["formato_id"] = formato_id
    b["sabores"] = b["sabores"][: int(formato.get("max_sabores", 1))]
    _guardar_borrador(b)
    return redirect(url_for("pedido.vista_pedido"))


@pedido_bp.route("/pedido/sabor/<sabor_id>", methods=["POST"])
@requiere_login
def alternar_sabor(sabor_id):
    cat = _catalogo()
    b = _borrador()
    formato = cat["formatos"].get(b["formato_id"])
    accion = request.form.get("accion", "agregar")
    if not formato:
        _error("Elige primero un formato.")
    elif sabor_id not in cat["sabores"]:
        _error("Ese sabor no existe o no está activo.")
    elif accion == "quitar":
        if sabor_id in b["sabores"]:
            b["sabores"].remove(sabor_id)
    elif len(b["sabores"]) >= int(formato.get("max_sabores", 1)):
        _error(f"{formato['nombre']} permite máximo {formato['max_sabores']} sabor(es).")
    else:
        b["sabores"].append(sabor_id)
    _guardar_borrador(b)
    return redirect(url_for("pedido.vista_pedido"))


@pedido_bp.route("/pedido/topping/<topping_id>", methods=["POST"])
@requiere_login
def alternar_topping(topping_id):
    cat = _catalogo()
    b = _borrador()
    if topping_id not in cat["toppings"]:
        _error("Ese topping no existe o no está activo.")
    elif topping_id in b["toppings"]:
        b["toppings"].remove(topping_id)
    else:
        b["toppings"].append(topping_id)
    _guardar_borrador(b)
    return redirect(url_for("pedido.vista_pedido"))


@pedido_bp.route("/pedido/agregar", methods=["POST"])
@requiere_login
def agregar_item():
    cat = _catalogo()
    b = _borrador()
    formato = cat["formatos"].get(b["formato_id"])
    if not formato:
        _error("Debes seleccionar un formato activo.")
        return redirect(url_for("pedido.vista_pedido"))

    sabores_ids = [i for i in b["sabores"] if i in cat["sabores"]]
    if len(sabores_ids) == 0:
        _error("Debes elegir al menos un sabor.")
        return redirect(url_for("pedido.vista_pedido"))
    if len(sabores_ids) > int(formato.get("max_sabores", 1)):
        _error(f"{formato['nombre']} permite máximo {formato['max_sabores']} sabor(es).")
        return redirect(url_for("pedido.vista_pedido"))

    toppings_ids = [i for i in b["toppings"] if i in cat["toppings"]]
    nuevo_item = {
        "formato_id": b["formato_id"],
        "formato_nombre": formato.get("nombre"),
        "sabores_ids": sabores_ids,
        "sabores_nombres": [cat["sabores"][i].get("nombre") for i in sabores_ids],
        "toppings_ids": toppings_ids,
        "toppings_nombres": [cat["toppings"][i].get("nombre") for i in toppings_ids],
        "subtotal": _precio_item(formato, toppings_ids, cat),
    }
    items = session.get("items_pedido", [])
    items.append(nuevo_item)
    session["items_pedido"] = items
    session.pop("borrador", None)
    return redirect(url_for("pedido.vista_pedido"))


@pedido_bp.route("/pedido/quitar/<int:indice>", methods=["POST"])
@requiere_login
def quitar_item(indice):
    items = session.get("items_pedido", [])
    if 0 <= indice < len(items):
        items.pop(indice)
        session["items_pedido"] = items
        if not items:
            session.pop("promocion_pedido_id", None)
    return redirect(url_for("pedido.vista_pedido"))


@pedido_bp.route("/pedido/agregar-combo/<promo_id>", methods=["POST"])
@requiere_login
def agregar_combo(promo_id):
    combo = datos_promos.obtener_promocion_vigente(promo_id)
    if not combo or combo.get("tipo") != "combo":
        _error("Ese combo ya no está disponible.")
        return redirect(url_for("pedido.vista_pedido"))

    nuevo_item = {
        "es_combo": True,
        "formato_id": None,
        "formato_nombre": f"Combo: {combo['titulo']}",
        "sabores_ids": [],
        "sabores_nombres": [combo.get("descripcion") or "Combo promocional"],
        "toppings_ids": [],
        "toppings_nombres": [],
        "subtotal": round(float(combo.get("precio_combo", 0)), 2),
    }
    items = session.get("items_pedido", [])
    items.append(nuevo_item)
    session["items_pedido"] = items
    session["mensaje_pedido"] = f"Combo '{combo['titulo']}' agregado al pedido."
    return redirect(url_for("pedido.vista_pedido"))


@pedido_bp.route("/pedido/aplicar-promocion", methods=["POST"])
@requiere_login
def aplicar_promocion():
    promo_id = request.form.get("promo_id", "").strip()
    if not promo_id:
        session.pop("promocion_pedido_id", None)
        return redirect(url_for("pedido.vista_pedido"))

    promo = datos_promos.obtener_promocion_vigente(promo_id)
    if not promo or promo.get("tipo") != "descuento":
        _error("La promoción seleccionada no está vigente.")
        return redirect(url_for("pedido.vista_pedido"))

    items = session.get("items_pedido", [])
    subtotal = round(sum(float(i["subtotal"]) for i in items), 2)
    minimo = float(promo.get("monto_minimo", 0))
    if subtotal < minimo:
        _error(f"Esta promoción requiere un pedido mínimo de Bs {minimo:.2f}.")
        return redirect(url_for("pedido.vista_pedido"))

    session["promocion_pedido_id"] = promo_id
    session["mensaje_pedido"] = f"Promoción '{promo['titulo']}' aplicada."
    return redirect(url_for("pedido.vista_pedido"))


@pedido_bp.route("/pedido/confirmar", methods=["POST"])
@requiere_login
def confirmar_pedido():
    items = session.get("items_pedido", [])
    if not items:
        _error("El pedido no tiene ítems.")
        return redirect(url_for("pedido.vista_pedido"))

    subtotal, descuento, total, promo_aplicada = _calcular_totales_pedido(items)
    promo_info = (
        {"id": promo_aplicada["_id"], "titulo": promo_aplicada["titulo"], "porcentaje": promo_aplicada["porcentaje"]}
        if promo_aplicada
        else None
    )

    try:
        pedido_obj = Pedido(items, total, subtotal_sin_descuento=subtotal, descuento=descuento, promocion=promo_info)
        pedido_id = datos.guardar_pedido(pedido_obj.toDbConnection())
    except ValueError as e:
        _error(str(e))
        return redirect(url_for("pedido.vista_pedido"))
    except Exception:
        _error("No se pudo guardar el pedido. Revisa la conexión a MongoDB Atlas.")
        return redirect(url_for("pedido.vista_pedido"))

    session.pop("items_pedido", None)
    session.pop("promocion_pedido_id", None)
    return redirect(url_for("ventas.vista_pago", pedido_id=pedido_id))