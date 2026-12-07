"""Trae cotizaciones, genera un resumen con IA, lo evalúa y guarda datos.json."""
import json
import os
import urllib.request
from datetime import date, datetime, timedelta, timezone

from evaluador import evaluar

MODELO_GEMINI = "gemini-2.5-flash"
MODELO_CLAUDE = "claude-haiku-5-5"
SALIDA = os.path.join(os.path.dirname(__file__), "..", "datos.json")
UA = "Mozilla/5.0 (compatible; panel-financiero/1.0; +https://cotizaargentina.com)"


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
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


DIAS_HISTORICO = 30
BASE_AD = "https://api.argentinadatos.com/v1"


def recortar(filas, campo, dias=DIAS_HISTORICO):
    """Devuelve los últimos `dias` días de una serie como [[fecha, valor], ...] ordenada."""
    limite = (date.today() - timedelta(days=dias)).isoformat()
    puntos = [
        [f["fecha"], f[campo]]
        for f in filas
        if f.get("fecha", "") >= limite and f.get(campo) is not None
    ]
    return sorted(puntos)


def historico():
    """Series de los últimos 30 días. Si una falla, se omite y las demás siguen."""
    h = {}
    for clave, casa in (("oficial", "oficial"), ("blue", "blue"), ("mep", "bolsa"), ("ccl", "contadoconliqui")):
        try:
            h[clave] = recortar(get_json(f"{BASE_AD}/cotizaciones/dolares/{casa}"), "venta")
        except Exception as e:
            print(f"No se pudo traer el histórico de {clave}:", e)
    try:
        h["riesgo_pais"] = recortar(get_json(f"{BASE_AD}/finanzas/indices/riesgo-pais"), "valor")
    except Exception as e:
        print("No se pudo traer el histórico de riesgo país:", e)
    return h


def elegir_modelo():
    """Gemini (gratis) si hay GEMINI_API_KEY; si no, Claude si hay ANTHROPIC_API_KEY."""
    if os.environ.get("GEMINI_API_KEY"):
        return MODELO_GEMINI
    if os.environ.get("ANTHROPIC_API_KEY"):
        return MODELO_CLAUDE
    return None


def pedir_gemini(prompt):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO_GEMINI}:generateContent"
    cuerpo = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": 400, "thinkingConfig": {"thinkingBudget": 0}},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(cuerpo).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": os.environ["GEMINI_API_KEY"],
            "User-Agent": UA,
        },
    )
    with urllib.request.urlopen(req, timeout=40) as r:
        j = json.load(r)
    return j["candidates"][0]["content"]["parts"][0]["text"].strip()


def pedir_claude(prompt):
    import anthropic  # se importa acá para poder correr los tests sin la librería

    cliente = anthropic.Anthropic()  # toma ANTHROPIC_API_KEY del entorno
    r = cliente.messages.create(
        model=MODELO_CLAUDE, max_tokens=300, messages=[{"role": "user", "content": prompt}]
    )
    return r.content[0].text.strip()


def generar_resumen(datos, modelo, feedback=""):
    prompt = (
        "Escribí en español rioplatense un resumen neutral de 2 o 3 oraciones sobre "
        "estos datos del mercado argentino. Usá solo los números que te paso, sin "
        "inventar otros, NO des recomendaciones de inversión y escribí como máximo 450 caracteres.\n"
        f"Datos: {json.dumps(datos, ensure_ascii=False)}\n{feedback}"
    )
    return pedir_gemini(prompt) if modelo == MODELO_GEMINI else pedir_claude(prompt)


def resumen_evaluado(datos, modelo):
    permitidos = [v for v in datos.values() if isinstance(v, (int, float))]
    feedback = ""
    for intento in range(2):  # un reintento si el evaluador rechaza
        texto = generar_resumen(datos, modelo, feedback)
        ev = evaluar(texto, permitidos)
        if ev["aprobado"]:
            return texto, ev
        print("Resumen rechazado:", texto)
        print("Motivo:", [c["detalle"] for c in ev["checks"] if not c["ok"]])
        feedback = "Tu intento anterior falló estos controles: " + "; ".join(
            c["detalle"] for c in ev["checks"] if not c["ok"]
        )
    return None, ev  # si falla dos veces, no se publica el texto


def main():
    datos = recolectar()
    modelo = elegir_modelo()
    resumen, ev = None, None
    if modelo:
        try:
            resumen, ev = resumen_evaluado(datos, modelo)
        except Exception as e:
            print("No se pudo generar el resumen con IA:", e)
    salida = {
        "actualizado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "datos": datos,
        "resumen_ia": resumen,
        "evaluacion": ev,
        "modelo": modelo,
        "historico": historico(),
    }
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=2)
    print("datos.json actualizado. Resumen aprobado:", bool(resumen))


if __name__ == "__main__":
    main()