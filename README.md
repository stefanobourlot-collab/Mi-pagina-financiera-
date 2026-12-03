# Panel Financiero Argentina

Panel web con cotizaciones del dólar, riesgo país y datos del BCRA, más un **resumen generado por IA que se valida automáticamente antes de publicarse**.

🌐 En vivo: https://cotizarargentina.com

## Qué hace

- **Frontend** (`index.html`): HTML, CSS y JavaScript sin dependencias. Muestra dólar (oficial, blue, MEP, CCL, tarjeta) con variación diaria, brechas contra el oficial, riesgo país, reservas y tasas del BCRA. Se actualiza solo cada 60 segundos. Tiene modo claro y oscuro.
- **Pipeline en Python** (`scripts/`): cada hora trae los datos, le pide a un modelo de IA un resumen en lenguaje natural, lo **evalúa** y guarda el resultado en `datos.json`.
- **Automatización** (`.github/workflows/actualizar.yml`): GitHub Actions corre el pipeline de lunes a viernes y sube `datos.json` al repo. Cloudflare publica el cambio solo.

## Arquitectura

```
GitHub Actions (cron, cada hora)
   │
   ├─ pytest                      ← si fallan los tests, no se publica nada
   ├─ scripts/actualizar.py
   │     ├─ recolectar()          → dolarapi.com, argentinadatos.com
   │     ├─ generar_resumen()     → Gemini (o Claude, según la clave disponible)
   │     └─ evaluar()             → scripts/evaluador.py
   └─ commit de datos.json
          │
          ▼
Cloudflare (despliegue automático) → index.html lee datos.json
```

## Evaluación de la salida de la IA

El texto del modelo **nunca se publica sin pasar por `scripts/evaluador.py`**, que hace tres controles:

1. **Fidelidad numérica:** todos los números del texto tienen que existir en los datos de entrada (con tolerancia por redondeo). Detecta números inventados.
2. **Sin recomendaciones de inversión:** rechaza lenguaje de consejo financiero.
3. **Largo máximo:** 600 caracteres.

Si el resumen falla, el pipeline lo reintenta **una vez** devolviéndole al modelo qué controles fallaron. Si vuelve a fallar, no se publica texto. La página muestra el resultado de cada control con ✔ o ✘.

## Decisiones de diseño

- **El modelo es intercambiable.** Si existe `GEMINI_API_KEY` usa Gemini (nivel gratuito); si no, usa Claude con `ANTHROPIC_API_KEY`. El evaluador no depende del proveedor.
- **Tolerancia a fallas.** Si la IA falla (por ejemplo, sin saldo o sin red), el pipeline igual actualiza los datos y la página sigue funcionando sin resumen.
- **Sin dependencias para los datos.** Se usa `urllib` de la biblioteca estándar, con `User-Agent` propio (algunas APIs devuelven 403 al de Python por defecto).
- **Secretos fuera del código.** Las claves viven en GitHub Secrets.
- **Tests antes de publicar.** El workflow corre `pytest` primero.

## Estructura

```
index.html                    Frontend
datos.json                    Salida del pipeline (lo genera el workflow)
scripts/actualizar.py         Recolección, generación con IA, evaluación y guardado
scripts/evaluador.py          Controles automáticos del resumen
tests/test_evaluador.py       Tests unitarios del evaluador
.github/workflows/actualizar.yml   Automatización
```

## Correrlo localmente

```bash
pip install pytest anthropic
pytest -q                                   # tests del evaluador
export GEMINI_API_KEY="tu_clave"            # en Windows (PowerShell): $env:GEMINI_API_KEY="tu_clave"
python scripts/actualizar.py                # genera datos.json
```

Para ver la página, abrí `index.html` en el navegador (o usá una extensión como Live Server).

## Limitaciones conocidas

- El resumen se genera una vez por hora; las tarjetas se refrescan cada minuto, así que pueden diferir levemente.
- La sección del BCRA depende de la API pública del BCRA y busca algunas series por nombre en su catálogo. Si una serie cambia o se discontinúa, la tarjeta muestra "—".
- El evaluador verifica números y lenguaje, pero no puede garantizar que cada afirmación del texto sea correcta (por ejemplo, la interpretación de una tendencia).

## Posibles mejoras

- Guardar un histórico de resúmenes y de resultados del evaluador para medir la tasa de rechazo por modelo.
- Sumar controles (consistencia de signos en las variaciones, detección de afirmaciones sin respaldo en los datos).
- Comparar proveedores (Gemini vs. Claude) con el mismo evaluador.