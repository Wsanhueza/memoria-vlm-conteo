# Conteo visual en VLMs de escala pequeña

Memoria de título, Ingeniería Civil Informática, Universidad Técnica Federico Santa María.
Autor: Walter Sanhueza. Profesor guía: Rodrigo Verschae.

Este repositorio evalúa cuatro modelos de visión y lenguaje (VLM) de 1 a 3B parámetros, sin
ajuste fino (*zero-shot*), en conteo visual y, de forma secundaria, en razonamiento espacial.
Incluye un benchmark sintético propio y una fase exploratoria de explicabilidad sobre moondream2.

Este README describe el estado de la rama `develop`. Las cifras de resultados están en la memoria,
no aquí.

---

## 1. Modelos

| Modelo | Parámetros | Componentes | Checkpoint en Hugging Face |
|---|---|---|---|
| moondream2 | 1,9B | SigLIP + Phi-1.5 | `vikhyatk/moondream2` (revisión `2025-06-21`) |
| Qwen2-VL-2B-Instruct | 2B | ViT de resolución dinámica + Qwen2-1.5B | `Qwen/Qwen2-VL-2B-Instruct` |
| InternVL3.5-1B-HF | 1,1B | InternViT-300M + LLM de la familia Qwen3 | `OpenGVLab/InternVL3_5-1B-HF` (revisión `9191dbcc…`) |
| InternVL2-1B (se reemplaza) | 1B | InternViT-300M + Qwen2-0.5B | `OpenGVLab/InternVL2-1B` |
| PaliGemma2-3B-mix-448 | 3B | SigLIP + Gemma2 | `google/paligemma2-3b-mix-448` (acceso restringido) |

## 2. Benchmarks

| Benchmark | Qué mide | Muestra evaluada | Carpeta |
|---|---|---|---|
| CAPTURe (Pothiraj et al., 2025) | Conteo con oclusión: parte de la imagen va tapada por una caja negra | 100 preguntas reales + 100 sintéticas, semilla 42 | `pruebas/capture/` |
| FSC-147 (Ranjan et al., 2021) | Conteo en fotos reales sin oclusión: las originales de las imágenes reales de CAPTURe | Las 100 originales de la muestra de CAPTURe real (`pruebas/fsc147/muestra_capture.csv`) | `pruebas/fsc147/` |
| TallyQA (Acharya, Kafle y Kanan, 2019) | Conteo en fotos reales ("How many…?"), preguntas simples y complejas | 300 preguntas, semilla 42 | `pruebas/tallyqa/` |
| OmniSpatial (Jia et al., 2025) | Razonamiento espacial, opción múltiple | 4 subtipos (`Geometric_Reasoning`, `Motion_Analysis`, `Egocentric`, `Allocentric`), no el benchmark completo | `pruebas/omnispatial/` |
| Sintético 2D (propio) | Conteo de figuras geométricas con la cantidad controlada; 4 tipos de pregunta (`conteo_general`, `conteo_forma`, `conteo_color`, `conteo_combinado`) | Lote v1 de 400 preguntas | generador en `benchmark_sintetico/`, pruebas en `pruebas/sintetico/` |

## 3. Estructura del repositorio

```
.
├── README.md
├── .env.example                  plantilla para HF_TOKEN (copiar como .env)
├── .gitignore
│
├── benchmark_sintetico/
│   ├── 2D.py                     generador del benchmark sintético (interfaz Gradio)
│   └── benchmark_2d_sintetico_lotes_2400_v2.zip   lote v2 (2.400 preguntas)
│
├── pruebas/                      una carpeta por benchmark, con una subcarpeta por modelo
│   ├── capture/
│   │   ├── <modelo>/             notebook y resultados de CAPTURe
│   │   ├── capture_v2/           re-ejecución de CAPTURe (ver 4.2)
│   │   └── reparseo_capture/     re-extracción del número en CAPTURe
│   ├── fsc147/<modelo>/          + muestra_capture.csv (lista de imágenes de la muestra)
│   ├── tallyqa/<modelo>/
│   ├── omnispatial/<modelo>/
│   ├── sintetico/<modelo>/       pruebas del sintético propio (lote v1)
│   ├── prueba_modelos/           pruebas cortas de modelos candidatos
│   └── explicabilidad/           ver sección 5
│
├── graficos/                     notebook de figuras de la parte 1
│   └── parte1/                   figuras A, B, C, C2, D' y D1' + tabla_resumen.csv
└── analisis/                     verificación estadística de las cifras de la memoria
```

Carpetas `<modelo>`: `InternVL3_5_1B`, `InternVL2_1B` (se reemplaza), `moondream2`,
`paligemma2_3b` (o `paligemma2`) y `qwen2_vl_2b` (o `qwen2vl` en OmniSpatial).

`dataset/` guarda los datos en local: en git solo van sus scripts y notebooks de descarga
(`capture.ipynb`, `tallyqa.py`, `omnispatial.ipynb`, `fsc147.ipynb`); las imágenes quedan fuera.
Tampoco van a git la carpeta de memoria, presentaciones y bibliografía, ni
`pruebas/explicabilidad/conjunto_v2/` (se obtiene descomprimiendo su zip).

## 4. Evaluación (CAPTURe, TallyQA, OmniSpatial y sintético)

### 4.1 Notebooks

Hay un notebook por benchmark y modelo: `piloto_<benchmark>_<modelo>.ipynb`. Todos corren en
Google Colab con una GPU T4, cada modelo en su propia sesión, y siguen la misma secuencia:

1. carga del modelo y del dataset;
2. muestreo con semilla 42;
3. por cada pregunta: armar el prompt, llamar a `predecir(imagen, pregunta)` con un tiempo
   máximo por pregunta, extraer la respuesta y calcular las métricas;
4. guardar `detalle_<benchmark>_<modelo>.csv` (una fila por pregunta, con la respuesta cruda)
   y `resultados_<benchmark>_<modelo>.txt` (resumen: métricas, VRAM pico, tiempos, fecha).

Lo único que cambia entre modelos es `predecir`. En los benchmarks de conteo, el número se
extrae con `extraer_entero()`; en OmniSpatial, `parsear_respuesta()` extrae la letra A–D.

Parámetros de generación tal como están en los notebooks:

| Benchmark | Instrucción de formato al final del prompt | Tope de tokens | Tiempo máximo por pregunta |
|---|---|---|---|
| CAPTURe y FSC-147 | "Respond with only the integer number, no other words." | 32 | 180 s (60 s en InternVL3.5) |
| TallyQA | "Respond with only the integer number, no other words." | 32 | 30–60 s según el modelo |
| OmniSpatial | "Answer with a single letter: A, B, C, or D." | 64 | 45–60 s según el modelo |
| Sintético | ninguna (la pregunta del `dataset.json` tal cual) | 64 | 30–60 s según el modelo |

### 4.2 CAPTURe: prompt actual y corridas anteriores

Los notebooks de CAPTURe piden solo el número: al prompt del paper se le agregó
"Respond with only the integer number, no other words." (la misma instrucción de TallyQA) y el
tope es de 32 tokens. En el subset sintético, la frase
del paper que pedía describir el patrón antes de contar ("First, state what the pattern is, then
give your final count.") se reemplazó por esa misma instrucción. Esta versión todavía no se corre.

Los resultados que hay hoy son de corridas anteriores, con respuestas largas:

- **v1:** los CSV y TXT dentro de `pruebas/capture/<modelo>/`. Se corrió con un tope de tokens
  bajo y varias respuestas quedaron cortadas.
- **v2:** `pruebas/capture/capture_v2/`. Misma muestra (semilla 42, mismas 200 preguntas), con
  tope de 512 tokens, 180 s, decodificación greedy y temperatura 0 en moondream2.

`pruebas/capture/reparseo_capture/reparsear_capture.py` vuelve a extraer el número desde
`respuesta_cruda` con una regla estricta (el último conteo enunciado de forma explícita), porque
`extraer_entero()` toma el primer número del texto y en las respuestas largas de CAPTURe captura
marcadores de lista y conteos parciales. `validacion_40.csv` es la revisión manual de esa regla.

### 4.3 InternVL3.5 y FSC-147

- **InternVL3.5-1B-HF** reemplaza a InternVL2-1B (`pruebas/capture/InternVL3_5_1B/` y
  `pruebas/tallyqa/InternVL3_5_1B/`). Usa `AutoProcessor` + `AutoModelForImageTextToText` en fp16, sin
  `trust_remote_code`, con la revisión fijada. El procesador corta la imagen en mosaicos de 448 px
  (hasta 12 más una miniatura); se deja así por defecto y se registra por pregunta. Además de las
  columnas de siempre, su CSV guarda `tokens_imagen`, `mosaicos`, `tokens_generados` (tokens que
  escribió el modelo, incluido el de fin) y `truncada` (`True` si se detuvo por el tope de tokens y
  no porque terminó la respuesta).
- **FSC-147** (`pruebas/fsc147/`): las originales sin caja negra de las 100 imágenes de la muestra de
  CAPTURe real, con la misma respuesta correcta (validado en `dataset/fsc147.ipynb`). El prompt es el
  de CAPTURe real sin las frases sobre la caja negra. El notebook lee `fsc147_muestra_capture.zip`,
  que se arma en local en `dataset/fsc147/` y se sube a Colab.

### 4.4 Prueba de modelos candidatos

`pruebas/prueba_modelos/` guarda pruebas cortas (pocas preguntas por benchmark) para decidir si un
modelo entra a la pipeline: si carga con el procesador oficial sin `trust_remote_code`, si cabe en
la T4, si greedy es determinista, si respeta la instrucción de formato y cuántos tokens de imagen
usa. Contiene la prueba de InternVL3-1B-hf e InternVL3.5-1B-HF (10 preguntas por benchmark, 128 tokens):
los dos pasaron todos los criterios con la instrucción de formato actual, y se eligió InternVL3.5.

## 5. Explicabilidad (moondream2, exploratoria)

Carpeta `pruebas/explicabilidad/`. El conjunto sale del lote v2 del sintético: 120 preguntas,
cada una en 4 versiones de imagen (`c0` original, `c1` sin 1 figura objetivo, `c2` sin 2,
`control` sin 1 figura no objetivo).

| Archivo | Qué hace | Dónde corre |
|---|---|---|
| `preparar_conjunto.py` / `preparar_conjunto_t70.py` | Arma el conjunto con figuras de 35 px (`conjunto_v2.zip`) o de 70 px (`conjunto_t70.zip`) | Local (CPU) |
| `01_conducta_moondream2*.ipynb` | Respuestas en las 4 versiones (oclusión) y localización por puntos con `point()` | Colab (T4) |
| `02_rollout_moondream2*.ipynb` | Attention rollout sobre el encoder visual | Colab (T4) |
| `03_gradcam_moondream2*.ipynb` | Grad-CAM y gradiente × entrada respecto del logit del primer token de la respuesta, en una muestra de 20 preguntas | Colab (T4) |
| `analizar_conducta.py`, `analizar_rollout.py`, `analizar_gradcam.py` | Resúmenes por pregunta e imagen (`python <script>.py` para 35 px; `python <script>.py _t70` para 70 px) | Local (CPU) |
| `generar_figuras.py` | Figuras de `resultados/figuras/` | Local (CPU) |
| `explicabilidad_utils.py` | Funciones comunes; reconstruye las máscaras de las figuras con `benchmark_sintetico/2D.py` | — |

Los notebooks leen el zip desde Google Drive (`MyDrive/memoria_explicabilidad/`). Los resultados
quedan en `resultados/35px/` (corrida principal) y `resultados/70px/` (prueba de escala); cada
carpeta tiene su `info_corrida.json` con la revisión del modelo, las versiones y la GPU.

## 6. Análisis y gráficos

- `graficos/figuras_parte1.ipynb`: las figuras de la parte 1 (A, B, C, C2, D' y D1') y
  `tabla_resumen.csv` en `graficos/parte1/`. Vuelve a extraer el número de `respuesta_cruda` con
  un solo parser, cuenta las respuestas sin número como error y usa intervalos de Wilson.
  Corre en local, sin GPU, y requiere `statsmodels`.
- `analisis/estadistica_cap4.py`: recalcula desde los CSV las cifras estadísticas de la memoria
  (borrador v5) y las compara con lo escrito. Uso desde la raíz:
  ```
  python analisis/estadistica_cap4.py
  python analisis/estadistica_cap4.py --capture pruebas/capture/capture_v2
  python analisis/estadistica_cap4.py --explic _t70
  ```

## 7. Reproducibilidad

- Semilla 42 en todos los muestreos.
- El token de Hugging Face va en `.env` (ver `.env.example`); `.env` no se sube.
- Versiones de `transformers` fijadas en cada notebook:

| Modelo | CAPTURe y TallyQA | OmniSpatial | Sintético | Explicabilidad |
|---|---|---|---|---|
| moondream2 | 4.57.6 | 4.57.6 | 4.46.3 | 4.46.3 |
| InternVL2-1B | 4.46.2 | 4.37.2 | 4.46.3 | — |
| Qwen2-VL-2B | 4.46.2 | ≥ 4.46.2 | 4.46.2 | — |
| PaliGemma2-3B | 4.46.2 | ≥ 4.45.0 | 4.46.2 | — |
| InternVL3.5-1B-HF | ≥ 4.52.1 (probado con 5.24.1; también FSC-147) | — | — | — |

## 8. Problemas conocidos del estado actual

- Las cifras de CAPTURe (v1 y v2) son de prompts anteriores; hay que volver a correr CAPTURe con
  el prompt actual. Mientras tanto, el notebook de figuras lee la v2.
- El sintético todavía no tiene instrucción de formato (ver la tabla de 4.1).
- Los resultados del sintético son del lote v1 (400 preguntas), cuyo zip ya no está en el
  repositorio. El lote v2 está en el repositorio, pero todavía no se evalúa con los 4 modelos.
- Los notebooks de explicabilidad mencionan `DISENO.md`, que ya no existe.
- Los timeouts, topes de tokens y versiones de `transformers` no son iguales entre notebooks
  (ver 4.1 y 7).
