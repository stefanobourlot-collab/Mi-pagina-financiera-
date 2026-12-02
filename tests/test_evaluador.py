import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from evaluador import evaluar, parsear_numero

PERMITIDOS = [1625, 1695, 1661.9, 960, 4.3]


def test_parsear_formato_argentino():
    assert parsear_numero("1.667,5") == 1667.5
    assert parsear_numero("960") == 960


def test_aprueba_resumen_correcto():
    assert evaluar("El oficial está en 1.625 y el riesgo país en 960 puntos.", PERMITIDOS)["aprobado"]


def test_rechaza_numero_inventado():
    assert not evaluar("El oficial está en 2.000 pesos.", PERMITIDOS)["aprobado"]


def test_rechaza_recomendacion():
    assert not evaluar("Te recomiendo comprar dólares, está a 1.625.", PERMITIDOS)["aprobado"]


def test_rechaza_texto_vacio():
    assert not evaluar("", PERMITIDOS)["aprobado"]
