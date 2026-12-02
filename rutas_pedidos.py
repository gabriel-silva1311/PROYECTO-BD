from flask import Blueprint, render_template, request, redirect, url_for, session
from auth import proteger_blueprint
# Para usar Atlas, cambia la línea de abajo por: import datos_recibidos_mongo_pedidos as datos
import datos_de_pedido_prueba as datos
from models.pedidos import Pedido

pedido_bp = Blueprint("pedido", __name__)
proteger_blueprint(pedido_bp, "administrador", "vendedor")

# ---------- ayudas ----------
def _catalogo():
    """Solo lo ACTIVO, indexado por _id (criterio 1)."""
    return {
        "formatos": {str(f["_id"]): f for f in datos.obtener_formatos(solo_activos=True)},
        "sabores": {str(s["_id"]): s for s in datos.obtener_sabores(solo_activos=True)},
        "toppings": {str(t["_id"]): t for t in datos.obtener_toppings(solo_activos=True)},
    }


def _borrador():
    """El ítem que se está armando: formato, sabores y toppings elegidos."""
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
    """Precio base del formato + suma de los toppings (criterio 3)."""
    if not formato:
        return 0.0
    extra = sum(float(cat["toppings"][t].get("precio", 0)) for t in toppings_ids if t in cat["toppings"])
    return round(float(formato.get("precio", 0)) + extra, 2)


def _calcular_total(items):
    return round(sum(float(item["subtotal"]) for item in items), 2)


# ---------- pantalla ----------
@pedido_bp.route("/pedido", methods=["GET"])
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

    items = session.get("items_pedido", [])
    return render_template(
        "pedidos.html",
        formatos=list(cat["formatos"].values()),
        grupos=grupos,
        toppings=list(cat["toppings"].values()),
        formato_actual=formato_actual,
        sabores_sel=[str(i) for i in sabores_sel],
        toppings_sel=[str(i) for i in toppings_sel],
        max_sabores=max_sabores,
        precio_item=_precio_item(formato_actual, toppings_sel, cat),
        items=items,
        total=_calcular_total(items),
        error=session.pop("error_pedido", None),
        mensaje=session.pop("mensaje_pedido", None),
    )


# ---------- armar el ítem ----------
@pedido_bp.route("/pedido/seleccionar-formato", methods=["POST"])
def seleccionar_formato():
    cat = _catalogo()
    formato_id = request.form.get("formato_id", "").strip()
    formato = cat["formatos"].get(formato_id)
    if not formato:
        _error("Ese formato no existe o no está activo.")
        return redirect(url_for("pedido.vista_pedido"))
    b = _borrador()
    b["formato_id"] = formato_id
    b["sabores"] = b["sabores"][:int(formato.get("max_sabores", 1))]  # si el nuevo formato permite menos
    _guardar_borrador(b)
    return redirect(url_for("pedido.vista_pedido"))


@pedido_bp.route("/pedido/sabor/<sabor_id>", methods=["POST"])
def alternar_sabor(sabor_id):
    """Marca o desmarca un sabor. El servidor NO deja pasar del máximo (criterio 2)."""
    cat = _catalogo()
    b = _borrador()
    formato = cat["formatos"].get(b["formato_id"])
    if not formato:
        _error("Elige primero un formato.")
    elif sabor_id not in cat["sabores"]:
        _error("Ese sabor no existe o no está activo.")
    elif sabor_id in b["sabores"]:
        b["sabores"].remove(sabor_id)
    elif len(b["sabores"]) >= int(formato.get("max_sabores", 1)):
        _error(f"{formato['nombre']} permite máximo {formato['max_sabores']} sabor(es).")
    else:
        b["sabores"].append(sabor_id)
    _guardar_borrador(b)
    return redirect(url_for("pedido.vista_pedido"))


@pedido_bp.route("/pedido/topping/<topping_id>", methods=["POST"])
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
def agregar_item():
    """Pasa el borrador a la lista de ítems (criterios 4 y 5)."""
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
        "sabores_nombres": [cat["sabores"][i].get("nombre") for i in sabores_ids],
        "toppings_nombres": [cat["toppings"][i].get("nombre") for i in toppings_ids],
        "subtotal": _precio_item(formato, toppings_ids, cat),
    }
    items = session.get("items_pedido", [])
    items.append(nuevo_item)
    session["items_pedido"] = items
    session.pop("borrador", None)
    return redirect(url_for("pedido.vista_pedido"))


@pedido_bp.route("/pedido/quitar/<int:indice>", methods=["POST"])
def quitar_item(indice):
    items = session.get("items_pedido", [])
    if 0 <= indice < len(items):
        items.pop(indice)
        session["items_pedido"] = items
    return redirect(url_for("pedido.vista_pedido"))


# ---------- confirmar ----------
@pedido_bp.route("/pedido/confirmar", methods=["POST"])
def confirmar_pedido():
    """Guarda el pedido con fecha y hora, ítems y total (criterio 6)."""
    items = session.get("items_pedido", [])
    if not items:
        _error("El pedido no tiene ítems.")
        return redirect(url_for("pedido.vista_pedido"))
    total = _calcular_total(items)
    try:
        numero = datos.guardar_pedido(Pedido(items, total).toDbConnection())
    except Exception:
        _error("No se pudo guardar el pedido. Revisa la conexión a la base de datos.")
        return redirect(url_for("pedido.vista_pedido"))
    session.pop("items_pedido", None)
    session["mensaje_pedido"] = f"Pedido #{numero} guardado. Total: Bs {total:.2f}"
    return redirect(url_for("pedido.vista_pedido"))