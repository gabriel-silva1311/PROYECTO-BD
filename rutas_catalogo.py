import os
import time
from flask import Blueprint, render_template, request, redirect, url_for, session
from werkzeug.utils import secure_filename
import datos_mongo_catalogo as datos
import datos_recibidos_mongo_pedidos as datos_pedidos
import datos_mongo_promociones as datos_promos
from rutas_auth import requiere_admin

catalogo_bp = Blueprint("catalogo", __name__)


EXTENSIONES_PERMITIDAS = {"png", "jpg", "jpeg", "gif", "webp", "svg"}


def _extension_valida(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in EXTENSIONES_PERMITIDAS


def _procesar_imagen(request_obj, imagen_actual=datos.IMAGEN_DEFECTO, es_edicion=False):
    archivo = request_obj.files.get("imagen_archivo")
    if archivo and archivo.filename:
        if not _extension_valida(archivo.filename):
            raise ValueError("Formato de imagen no válido. Usa PNG, JPG, WEBP, GIF o SVG.")
        nombre_seguro = f"{int(time.time())}_{secure_filename(archivo.filename)}"
        ruta_guardado = os.path.join("static", "uploads", nombre_seguro)
        archivo.save(ruta_guardado)
        return f"/static/uploads/{nombre_seguro}"

    url_manual = request_obj.form.get("imagen_url", "").strip()
    if url_manual:
        return url_manual

    if es_edicion:
        return datos.IMAGEN_DEFECTO

    return imagen_actual or datos.IMAGEN_DEFECTO


@catalogo_bp.route("/menu", methods=["GET"])
def menu_cliente():
    formatos = datos_pedidos.obtener_formatos(solo_activos=True)
    sabores = datos_pedidos.obtener_sabores(solo_activos=True)
    toppings = datos_pedidos.obtener_toppings(solo_activos=True)
    promociones = datos_promos.listar_promociones(solo_vigentes=True)

    grupos = {}
    for s in sabores:
        grupos.setdefault(s.get("categoria") or "General", []).append(s)

    return render_template(
        "menu.html",
        formatos=formatos,
        grupos=grupos,
        toppings=toppings,
        promociones=promociones,
    )


@catalogo_bp.route("/catalogo", methods=["GET"])
@requiere_admin
def redirigir_catalogo():
    return redirect(url_for("catalogo.listar_catalogo", **request.args))


@catalogo_bp.route("/products", methods=["GET"])
@requiere_admin
def listar_catalogo():
    coleccion = request.args.get("coleccion", "").strip()
    busqueda = request.args.get("busqueda", "").strip()
    categoria = request.args.get("categoria", "").strip()
    p_min_str = request.args.get("precio_min", "").strip()
    p_max_str = request.args.get("precio_max", "").strip()

    try:
        precio_min = float(p_min_str) if p_min_str != "" else None
    except ValueError:
        precio_min = None
        p_min_str = ""

    try:
        precio_max = float(p_max_str) if p_max_str != "" else None
    except ValueError:
        precio_max = None
        p_max_str = ""

    productos = datos.listar_catalogo(coleccion, busqueda, categoria, precio_min, precio_max)
    categorias = datos.obtener_categorias()

    return render_template(
        "catalogo_lista.html",
        productos=productos,
        categorias=categorias,
        filtros={
            "coleccion": coleccion,
            "busqueda": busqueda,
            "categoria": categoria,
            "precio_min": p_min_str,
            "precio_max": p_max_str,
        },
        mensaje=session.pop("mensaje_cat", None),
        error=session.pop("error_cat", None),
    )


@catalogo_bp.route("/products/new", methods=["GET", "POST"])
@requiere_admin
def nuevo_item():
    if request.method == "POST":
        coleccion = request.form.get("coleccion", "sabores").strip()
        nombre = request.form.get("nombre", "").strip()
        descripcion = request.form.get("descripcion", "").strip()
        categoria = request.form.get("categoria", "").strip() or coleccion.capitalize()

        try:
            precio = float(request.form.get("precio", 0))
            stock = int(request.form.get("stock", 0))
            max_sabores = int(request.form.get("max_sabores", 1))
        except ValueError:
            return render_template("catalogo_nuevo.html", error="Revisa los valores numéricos.")

        if not nombre:
            return render_template("catalogo_nuevo.html", error="El nombre es obligatorio.")
        if precio < 0 or stock < 0:
            return render_template("catalogo_nuevo.html", error="El precio y el stock no pueden ser negativos.")
        if coleccion == "formatos" and max_sabores < 1:
            return render_template("catalogo_nuevo.html", error="Un formato debe permitir al menos 1 sabor.")

        try:
            imagen = _procesar_imagen(request)
        except ValueError as e:
            return render_template("catalogo_nuevo.html", error=str(e))

        doc = {
            "nombre": nombre,
            "descripcion": descripcion,
            "precio": round(precio, 2),
            "stock": stock,
            "categoria": categoria,
            "imagen": imagen,
            "activo": False if stock == 0 else (request.form.get("activo") == "on"),
        }
        if coleccion == "formatos":
            doc["max_sabores"] = max_sabores

        datos.crear_item(coleccion, doc)
        session["mensaje_cat"] = f"'{nombre}' agregado correctamente al catálogo."
        return redirect(url_for("catalogo.listar_catalogo"))

    return render_template("catalogo_nuevo.html")


@catalogo_bp.route("/products/<item_id>", methods=["GET"])
@requiere_admin
def detalle_item(item_id):
    item = datos.obtener_producto_por_id(item_id)
    if not item:
        session["error_cat"] = "Producto no encontrado."
        return redirect(url_for("catalogo.listar_catalogo"))
    return render_template("catalogo_detalle.html", item=item)


@catalogo_bp.route("/products/<item_id>/edit", methods=["GET", "POST"])
@requiere_admin
def editar_item(item_id):
    item = datos.obtener_producto_por_id(item_id)
    if not item:
        session["error_cat"] = "Producto no encontrado."
        return redirect(url_for("catalogo.listar_catalogo"))

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        descripcion = request.form.get("descripcion", "").strip()
        categoria = request.form.get("categoria", "").strip() or item["coleccion"].capitalize()

        try:
            precio = float(request.form.get("precio", 0))
            stock = int(request.form.get("stock", 0))
            max_sabores = int(request.form.get("max_sabores", 1))
        except ValueError:
            return render_template("catalogo_editar.html", item=item, error="Valores numéricos inválidos.")

        if not nombre or precio < 0 or stock < 0:
            return render_template("catalogo_editar.html", item=item, error="Nombre obligatorio y valores no negativos.")
        if item["coleccion"] == "formatos" and max_sabores < 1:
            return render_template("catalogo_editar.html", item=item, error="Mínimo 1 sabor permitido.")

        try:
            imagen = _procesar_imagen(request, item.get("imagen"), es_edicion=True)
        except ValueError as e:
            return render_template("catalogo_editar.html", item=item, error=str(e))

        actualizado = {
            "nombre": nombre,
            "descripcion": descripcion,
            "precio": round(precio, 2),
            "stock": stock,
            "categoria": categoria,
            "imagen": imagen,
            "activo": False if stock == 0 else (request.form.get("activo") == "on"),
        }
        if item["coleccion"] == "formatos":
            actualizado["max_sabores"] = max_sabores

        datos.actualizar_producto_por_id(item_id, actualizado)
        session["mensaje_cat"] = f"'{nombre}' actualizado."
        return redirect(url_for("catalogo.listar_catalogo"))

    return render_template("catalogo_editar.html", item=item)


@catalogo_bp.route("/products/<item_id>/delete", methods=["GET", "POST"])
@requiere_admin
def eliminar_item(item_id):
    item = datos.obtener_producto_por_id(item_id)
    if not item:
        session["error_cat"] = "Producto no encontrado."
        return redirect(url_for("catalogo.listar_catalogo"))

    if request.method == "POST":
        datos.eliminar_producto_por_id(item_id)
        session["mensaje_cat"] = f"'{item['nombre']}' eliminado definitivamente."
        return redirect(url_for("catalogo.listar_catalogo"))

    return render_template("catalogo_eliminar.html", item=item)


@catalogo_bp.route("/products/<item_id>/toggle", methods=["POST"])
@requiere_admin
def toggle_item(item_id):
    datos.alternar_activo_por_id(item_id)
    return redirect(url_for("catalogo.listar_catalogo"))

@catalogo_bp.route("/catalogo/sembrar", methods=["POST"])
@requiere_admin
def sembrar_datos():
    datos.sembrar_datos_iniciales()
    session["mensaje_cat"] = "Catálogo inicial cargado en MongoDB Atlas."
    return redirect(url_for("catalogo.listar_catalogo"))