from datetime import datetime

class Pedido:
    def __init__(self, items, total, subtotal_sin_descuento=None, descuento=0.0, promocion=None):
        self.items = items
        self.subtotal_sin_descuento = round(float(subtotal_sin_descuento if subtotal_sin_descuento is not None else total), 2)
        self.descuento = round(float(descuento or 0.0), 2)
        self.promocion = promocion
        self.total = round(float(total), 2)
        self.fecha_hora = datetime.now()
        self.estado = "pendiente"

    def toDbConnection(self):
        return {
            "items": self.items,
            "subtotal_sin_descuento": self.subtotal_sin_descuento,
            "descuento": self.descuento,
            "promocion": self.promocion,
            "total": self.total,
            "fecha_hora": self.fecha_hora,
            "estado": self.estado,
        }