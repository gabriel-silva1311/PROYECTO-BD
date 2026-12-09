from collections import Counter
from datetime import timedelta


class ReporteVentas:
    """Resumen de las ventas pagadas entre dos fechas (ambas incluidas)."""

    TOP = 5

    def __init__(self, fecha_inicio, fecha_fin, pedidos):
        self.fecha_inicio = fecha_inicio
        self.fecha_fin = fecha_fin
        self.pedidos = pedidos

        self.total_recaudado = round(sum(float(p.get("total", 0)) for p in pedidos), 2)
        self.cantidad_pedidos = len(pedidos)
        # Si no hay pedidos el promedio queda en 0, para no dividir entre cero
        self.ticket_promedio = (
            round(self.total_recaudado / self.cantidad_pedidos, 2) if self.cantidad_pedidos else 0.0
        )

        self.dias, self.totales_por_dia = self._ventas_por_dia()
        self.top_sabores, self.top_formatos = self._rankings()

    def _ventas_por_dia(self):
        por_dia = {}
        for p in self.pedidos:
            dia = p["fecha_pago"].date()
            por_dia[dia] = por_dia.get(dia, 0.0) + float(p.get("total", 0))

        # Se recorre cada día del rango, así los días sin ventas aparecen en 0
        dias, totales = [], []
        dia = self.fecha_inicio
        while dia <= self.fecha_fin:
            dias.append(dia.strftime("%d/%m"))
            totales.append(round(por_dia.get(dia, 0.0), 2))
            dia += timedelta(days=1)
        return dias, totales

    def _rankings(self):
        sabores, formatos = Counter(), Counter()
        for p in self.pedidos:
            for item in p.get("items", []):
                if item.get("formato_nombre"):
                    formatos[item["formato_nombre"]] += 1
                if not item.get("es_combo") and not str(item.get("formato_nombre", "")).startswith("Combo:"):
                    for sabor in item.get("sabores_nombres", []):
                        sabores[sabor] += 1
        return sabores.most_common(self.TOP), formatos.most_common(self.TOP)

    def filas_csv(self):
        """Encabezado y una fila por pedido, listos para csv.writer."""
        filas = [["Fecha y hora", "Ticket", "Método de pago", "Ítems", "Total (Bs)"]]
        for p in self.pedidos:
            filas.append([
                p["fecha_pago"].strftime("%Y-%m-%d %H:%M"),
                p.get("numero_ticket", ""),
                p.get("metodo_pago", ""),
                self._describir_items(p.get("items", [])),
                "%.2f" % float(p.get("total", 0)),
            ])
        return filas

    @staticmethod
    def _describir_items(items):
        partes = []
        for item in items:
            nombre = item.get("formato_nombre", "")
            sabores = ", ".join(item.get("sabores_nombres", []))
            partes.append(f"{nombre} ({sabores})" if sabores else nombre)
        return " | ".join(partes)