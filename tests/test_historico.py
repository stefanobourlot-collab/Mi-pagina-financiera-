import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from actualizar import recortar


def dia(n):
    return (date.today() - timedelta(days=n)).isoformat()


def test_recortar_deja_solo_ultimos_dias_y_ordena():
    filas = [
        {"fecha": dia(1), "venta": 1650},
        {"fecha": dia(100), "venta": 900},
        {"fecha": dia(10), "venta": 1600},
    ]
    assert recortar(filas, "venta") == [[dia(10), 1600], [dia(1), 1650]]


def test_recortar_ignora_valores_nulos():
    assert recortar([{"fecha": dia(1), "venta": None}], "venta") == []