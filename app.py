import os
from flask import Flask, render_template
from rutas_pedidos import pedido_bp
from auth import auth_bp

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "heladeria-clave-local")
app.register_blueprint(pedido_bp)
app.register_blueprint(auth_bp)


@app.route('/')
def home():
    return render_template('index.html')


if __name__ == '__main__':
    app.run(debug=True, port=5000)