import os
from flask import Flask, render_template, session
from rutas_auth import auth_bp, inicializar_usuarios
from rutas_catalogo import catalogo_bp
from rutas_pedidos import pedido_bp
from rutas_ventas import ventas_bp
from rutas_reportes import reportes_bp 
from rutas_resenas import resenas_bp
from rutas_pendientes import pendientes_bp
from rutas_usuarios import usuarios_bp
from rutas_insumos import insumos_bp
from rutas_promociones import promociones_bp
from datos_mongo_insumos import contar_alertas_stock

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "heladeria-clave-local")

os.makedirs(os.path.join("static", "uploads"), exist_ok=True)
default_img_path = os.path.join("static", "uploads", "default.svg")
if not os.path.exists(default_img_path):
    with open(default_img_path, "w", encoding="utf-8") as f:
        f.write(
            '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200" viewBox="0 0 300 200">'
            '<rect width="300" height="200" fill="#e9ecef"/>'
            '<text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle" '
            'fill="#6c757d" font-family="sans-serif" font-size="18">Sin imagen</text></svg>'
        )

app.register_blueprint(auth_bp)
app.register_blueprint(catalogo_bp)
app.register_blueprint(pedido_bp)
app.register_blueprint(ventas_bp)
app.register_blueprint(reportes_bp)
app.register_blueprint(resenas_bp)
app.register_blueprint(pendientes_bp)
app.register_blueprint(usuarios_bp)
app.register_blueprint(insumos_bp)
app.register_blueprint(promociones_bp)

try:
    inicializar_usuarios()
except Exception as e:
    print(f"Aviso al inicializar usuarios: {e}")


@app.context_processor
def inyectar_alertas_stock():
    if session.get("rol") == "admin":
        return {"alertas_stock": contar_alertas_stock()}
    return {"alertas_stock": 0}


@app.route("/")
def home():
    return render_template(
        "index.html",
        error=session.pop("error_global", None),
        mensaje=session.pop("mensaje_global", None),
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)