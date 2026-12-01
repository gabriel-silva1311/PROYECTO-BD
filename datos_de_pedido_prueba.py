"""Datos de ejemplo en memoria, para probar HU-03 sin Atlas.
Temporal: cuando haya catálogo, en rutas_pedidos.py se cambia el import a datos_mongo.
"""

FORMATOS = [
    {"_id": "f1", "nombre": "Cono simple", "precio": 8.0, "max_sabores": 1, "activo": True},
    {"_id": "f2", "nombre": "Vaso doble", "precio": 15.0, "max_sabores": 2, "activo": True},
    {"_id": "f3", "nombre": "Pote 1/2 kg", "precio": 45.0, "max_sabores": 3, "activo": True},
    {"_id": "f4", "nombre": "Barquillo especial", "precio": 20.0, "max_sabores": 2, "activo": False},
]

SABORES = [
    {"_id": "s1", "nombre": "Vainilla", "categoria": "Cremas", "activo": True},
    {"_id": "s2", "nombre": "Chocolate", "categoria": "Cremas", "activo": True},
    {"_id": "s3", "nombre": "Limón", "categoria": "Al agua", "activo": True},
    {"_id": "s4", "nombre": "Frutilla", "categoria": "Al agua", "activo": True},
    {"_id": "s5", "nombre": "Dulce de leche", "categoria": "Premium", "activo": True},
    {"_id": "s6", "nombre": "Pistacho", "categoria": "Premium", "activo": False},
]

TOPPINGS = [
    {"_id": "t1", "nombre": "Chispas de chocolate", "precio": 3.0, "activo": True},
    {"_id": "t2", "nombre": "Salsa de frutilla", "precio": 2.0, "activo": True},
    {"_id": "t3", "nombre": "Maní picado", "precio": 2.5, "activo": False},
]

PEDIDOS = []  # reemplaza a la colección "pedidos"


def obtener_formatos(solo_activos=True):
    return [f for f in FORMATOS if f["activo"] or not solo_activos]


def obtener_sabores(solo_activos=True):
    return [s for s in SABORES if s["activo"] or not solo_activos]


def obtener_toppings(solo_activos=True):
    return [t for t in TOPPINGS if t["activo"] or not solo_activos]


def guardar_pedido(documento):
    PEDIDOS.append(documento)
    return len(PEDIDOS)  # número de pedido provisional