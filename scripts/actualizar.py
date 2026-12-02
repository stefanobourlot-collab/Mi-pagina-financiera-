"""Trae cotizaciones, genera un resumen con IA, lo evalúa y guarda datos.json."""
import json
import os
import urllib.request
from datetime import datetime, timezone

from evaluador import evaluar

MODELO = "claude-haiku-5-5"
SALIDA = os.path.join(os.path.dirname(__file__), "..", "datos.json")


def get_json(url):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; panel-financiero/1.0; +https://cotizarargentina.com)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def recolectar():
    dolares = {d["casa"]: d["venta"] for d in get_json("https://dolarapi.com/v1/dolares")}
    riesgo = get_json("https://api.argentinadatos.com/v1/finanzas/indices/riesgo-pais/ultimo")["valor"]
    oficial = dolares["oficial"]
    datos = {
        "oficial": oficial,
        "blue": dolares["blue"],
        "mep": dolares["bolsa"],
        "ccl": dolares["contadoconliqui"],
        "riesgo_pais": riesgo,
    }
    for k in ("blue", "mep", "ccl"):
        datos[f"brecha_{k}_pct"] = round((datos[k] / oficial - 1) * 100, 1)
    return datos


def generar_resumen(datos, feedback=""):
    import anthropic  # se importa acá para poder correr los tests sin la librería

    prompt = (
        "Escribí en español rioplatense un resumen neutral de 2 o 3 oraciones sobre "
        "estos datos del mercado argentino. Usá solo los números que te paso, sin "
        "inventar otros, y NO des recomendaciones de inversión.\n"
        f"Datos: {json.dumps(datos, ensure_ascii=False)}\n{feedback}"
    )
    cliente = anthropic.Anthropic()  # toma ANTHROPIC_API_KEY del entorno
    r = cliente.messages.create(
        model=MODELO, max_tokens=300, messages=[{"role": "user", "content": prompt}]
    )
    return r.content[0].text.strip()


def resumen_evaluado(datos):
    permitidos = [v for v in datos.values() if isinstance(v, (int, float))]
    feedback = ""
    for intento in range(2):  # un reintento si el evaluador rechaza
        texto = generar_resumen(datos, feedback)
        ev = evaluar(texto, permitidos)
        if ev["aprobado"]:
            return texto, ev
        feedback = "Tu intento anterior falló estos controles: " + "; ".join(
            c["detalle"] for c in ev["checks"] if not c["ok"]
        )
    return None, ev  # si falla dos veces, no se publica el texto


def main():
    datos = recolectar()
    resumen, ev = (None, None)
        if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            resumen, ev = resumen_evaluado(datos)
        except Exception as e:
            print("No se pudo generar el resumen con IA:", e)
    salida = {
        "actualizado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "datos": datos,
        "resumen_ia": resumen,
        "evaluacion": ev,
        "modelo": MODELO,
    }
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=2)
    print("datos.json actualizado. Resumen aprobado:", bool(resumen))


if __name__ == "__main__":
    main()
