"""Evaluador automático del resumen generado por IA.

Chequea que el texto (1) solo use números que existan en los datos,
(2) no dé recomendaciones de inversión y (3) tenga un largo razonable.
"""
import re

PALABRAS_PROHIBIDAS = ("recomend", "recomiend", "comprá", "compra ya", "vendé", "invertí", "conviene")
MAX_CARACTERES = 600


def parsear_numero(texto):
    """Convierte '1.667,5' (formato es-AR) en 1667.5."""
    limpio = texto.strip(".,").replace(".", "").replace(",", ".")
    try:
        return float(limpio)
    except ValueError:
        return None


def numeros_en_texto(texto):
    encontrados = re.findall(r"\d[\d.,]*", texto)
    return [n for n in (parsear_numero(e) for e in encontrados) if n is not None]


def numero_valido(n, permitidos):
    tolerancia = 0.5 if n >= 100 else 0.06
    return any(abs(n - p) <= tolerancia for p in permitidos)


def evaluar(resumen, permitidos):
    """Devuelve {'aprobado': bool, 'checks': [{'nombre','ok','detalle'}]}."""
    checks = []

    no_verificados = [n for n in numeros_en_texto(resumen) if not numero_valido(n, permitidos)]
    checks.append({
        "nombre": "Los números coinciden con los datos",
        "ok": not no_verificados,
        "detalle": f"No verificados: {no_verificados}" if no_verificados else "Todos verificados",
    })

    prohibidas = [p for p in PALABRAS_PROHIBIDAS if p in resumen.lower()]
    checks.append({
        "nombre": "Sin recomendaciones de inversión",
        "ok": not prohibidas,
        "detalle": f"Encontradas: {prohibidas}" if prohibidas else "Ninguna",
    })

    checks.append({
        "nombre": f"Largo máximo {MAX_CARACTERES} caracteres",
        "ok": 0 < len(resumen) <= MAX_CARACTERES,
        "detalle": f"{len(resumen)} caracteres",
    })

    return {"aprobado": all(c["ok"] for c in checks), "checks": checks}
