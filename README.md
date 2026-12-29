# Conteo visual en VLMs de escala pequeña

Memoria de título, Ingeniería Civil Informática, Universidad Técnica Federico Santa María.
Autor: Walter Sanhueza. Profesor guía: Rodrigo Verschae.

Este repositorio evalúa cuatro modelos de visión y lenguaje (VLM) de 1 a 3B parámetros, sin ajuste
fino (*zero-shot*), en conteo visual. Usa cuatro benchmarks de conteo (dos de fotos reales, uno con
oclusión y uno sintético propio) y una fase exploratoria de explicabilidad sobre moondream2. La
pregunta de investigación y las hipótesis están en [`HIPOTESIS.md`](HIPOTESIS.md).

Este README describe el estado de la rama `develop`. Las cifras de resultados van en la memoria, no aquí.

**Estado actual:** los 16 notebooks de conteo (4 modelos × 4 benchmarks) están listos y comparten el
mismo protocolo (sección 3). Falta correrlos en Colab Pro con GPU L4.

---

## 1. Modelos

Los cuatro se usan *zero-shot* y con la revisión del checkpoint fijada.

| Modelo | Parámetros | Componentes | Checkpoint en Hugging Face | Revisión | `transformers` |
|---|---|---|---|---|---|
| moondream2 | 1,9B | SigLIP + Phi-1.5 | `vikhyatk/moondream2` | `9a7d4024…` (2025-06-21) | 4.57.6 |
| Qwen2-VL-2B-Instruct | 2B | ViT de resolución dinámica + Qwen2-1.5B | `Qwen/Qwen2-VL-2B-Instruct` | `1860c46f…` | 4.46.2 |
| InternVL3.5-1B-HF | 1,1B | InternViT-300M + LLM de la familia Qwen3 | `OpenGVLab/InternVL3_5-1B-HF` | `9191dbcc…` | ≥ 4.52.1 (la de Colab; probado con 5.24.1) |
| PaliGemma2-3B-mix-448 | 3B | SigLIP + Gemma2 | `google/paligemma2-3b-mix-448` (acceso restringido) | `1406c92e…` | 4.46.2 |

Cómo entra la imagen en cada modelo:

- **moondream2:** usa `trust_remote_code`. Cada imagen se codifica una vez con `encode_image()` y se consulta
  con `query()`. Entrega 729 tokens de imagen al LLM; lo que varía con la imagen es el número de recortes,
  que se guarda en `n_crops`.
- **Qwen2-VL-2B:** resolución dinámica. El número de tokens de imagen depende del tamaño de la imagen.
- **InternVL3.5-1B-HF:** `AutoProcessor` + `AutoModelForImageTextToText`, sin `trust_remote_code`. El procesador
  corta la imagen en mosaicos de 448 px (hasta 12, más una miniatura); se deja así por defecto y el número
  de mosaicos se guarda en `mosaicos`.
- **PaliGemma2-3B-mix-448:** imagen reescalada a 448 × 448, que produce 1.024 tokens de imagen fijos (32 × 32
  parches de 14 px). Necesita aceptar la licencia en Hugging Face y un
  token (ver sección 8).

## 2. Benchmarks

| Benchmark | Qué mide | Muestra | Carpeta |
|---|---|---|---|
| TallyQA (Acharya, Kafle y Kanan, 2019) | Conteo en fotos reales ("How many…?"), preguntas simples y complejas | 300 preguntas del `test.json` oficial, estratificadas por `issimple`, semilla 42 | `pruebas/tallyqa/` |
| CAPTURe (Pothiraj et al., 2025) | Conteo con oclusión: una caja negra tapa parte de la imagen | 100 reales + 100 sintéticas, semilla 42 | `pruebas/capture/` |
| FSC-133 (Hobley y Prisacariu, 2022) | Conteo en fotos reales de objetos densos, sin oclusión | 200 imágenes con 7–150 objetos, en 4 estratos | `pruebas/fsc133/` |
| Sintético 2D revisado (propio) | Conteo de figuras planas con cantidad, distractores y tamaño controlados | 525 imágenes, semilla 42 | `benchmark_sintetico/2D_rev.py` y `pruebas/sintetico_rev/` |
| Explicabilidad (exploratoria) | Si la respuesta de moondream2 depende de las figuras presentes | 120 preguntas sintéticas, con figuras de 35 px y de 70 px | `pruebas/explicabilidad/` |

### 2.1 TallyQA

Preguntas del `test.json` oficial (repositorio `manoja328/tallyqa`) con imágenes de Visual Genome. El
notebook descarga los datos. La pregunta original se usa tal cual, más el sufijo común.

### 2.2 CAPTURe

Los notebooks descargan el dataset desde Hugging Face (`atinp/CAPTURe`). La muestra es la misma de siempre:
`df.sample(random_state=42)`, 100 filas reales y 100 sintéticas.

- **Real:** *"Count the exact number of {object} in the image. Assume the pattern of {object} continues
  behind any black box. Provide the total number of {object} as if the black box were not there."* + sufijo.
- **Sintético:** *"Your task is to count objects in the image. Assume the pattern of {color} {shape}s
  continues behind the black box."* + sufijo. Es la frase del paper sin la instrucción de describir el patrón.
- **Objeto del prompt en las reales:** es la descripción de FSC-147-D de cada imagen (Amini-Naieni et al.,
  2023), sin el "the" inicial. En la muestra cambia el objeto en 17 imágenes cuyo nombre de clase no dice
  qué se cuenta; por ejemplo, `cupcake tray` cuenta cupcakes en unas imágenes y huecos vacíos en otras. El
  CSV guarda el nombre original en `categoria_original`.

### 2.3 FSC-133

Muestra independiente de CAPTURe. Está en `pruebas/fsc133/muestra_fsc133.csv`:

- anotaciones de FSC-133 (la versión de FSC-147 sin imágenes repetidas ni conteos en conflicto) y semilla 42;
- 4 estratos de 50 imágenes: `7-15`, `16-30`, `31-60` y `61-150`, con 50 clases distintas en cada estrato;
- se excluyen las 100 imágenes de la muestra de CAPTURe real y la clase `mini blinds`, que cuenta las
  láminas de la persiana y no las persianas;
- el objeto del prompt es la descripción de FSC-147-D de cada imagen, sin el "the" inicial. La regla por clase
  está en `pruebas/fsc133/mapeo_clases.csv`;
- el CSV guarda el `split` de FSC-133 (train/val/test) y 3 imágenes extra con `uso = calentamiento`.

Prompt: *"How many {objeto} are there in the image?"* + sufijo. El notebook lee `fsc133_muestra.zip`
(`manifiesto.csv` + `images/`), que se arma en local con `dataset/fsc133.ipynb` y se sube a Colab. Ese
notebook baja las anotaciones de FSC-133 (repositorio `ActiveVisionLab/LearningToCountAnything`), FSC-147-D
(repositorio de CounTX) y las imágenes de FSC-147, comprueba sus MD5 y las reglas de la muestra, y arma el zip.

### 2.4 Sintético 2D revisado

`benchmark_sintetico/2D_rev.py` es un script de línea de comandos en Python + Pillow, sin Gradio:

```
python benchmark_sintetico/2D_rev.py      # genera benchmark_2d_sintetico_rev/ y su .zip en benchmark_sintetico/
```

- **Imágenes:** 1024 × 1024, fondo gris (200, 200, 200), 4 formas (cuadrado, círculo, triángulo, rombo) y
  8 colores, con borde oscuro de 2 px. Una pregunta por imagen. En `distractores`, si el objetivo es azul
  (*blue*) no hay figuras celestes (*light blue*) en la escena, y al revés, porque "blue" está contenido en
  "light blue".
- **Sin solapamiento:** las cajas de dos figuras quedan separadas al menos por `pad = 4 px`, también respecto
  del borde del lienzo. Si una figura no cabe en 500 intentos, el script se detiene con error; nunca achica
  ni omite figuras.
- **Determinismo:** cada escena base usa su propio `random.Random`, derivado de la semilla 42.
- **Verificación:** al terminar, `verificar_dataset()` revisa con `assert` el total de imágenes, que no haya
  solapamientos, la respuesta correcta y el emparejamiento de las condiciones.

| Experimento | Imágenes | Diseño | Pregunta |
|---|---|---|---|
| `solo_contar` | 225 | Figuras de 50 px, forma y color al azar. Estratos `1-15` (todos los enteros, 5 imágenes c/u), `16-30` (17, 21, 24, 27, 29), `31-60` (33, 39, 46, 52, 58) y `61-150` (67, 84, 107, 127, 147), con 10 imágenes por valor. Desde 16 no hay múltiplos de 5. | *"How many shapes are there in total in the image?"* |
| `distractores` | 180 | 60 escenas base con K = 0..9 objetivos iguales (6 por valor), en 3 condiciones sobre las mismas posiciones: `ninguno`, `distinto` (15 distractores de otra forma y otro color) y `parecido` (15 distractores que comparten la forma o el color, mitad y mitad) | *"How many {color} {shape}s are there in the image?"* |
| `tamano` | 120 | 60 escenas base con N = 12, 24 o 36 (20 por valor), en 2 versiones con los mismos centros, formas y colores: `35px` y `70px` | *"How many shapes are there in total in the image?"* |

El zip trae `manifiesto.csv` (`id`, `experimento`, `escena_base`, `condicion`, `estrato`, `image_file`,
`pregunta`, `ground_truth`, `tamano_px`, `n_total`, `n_objetivos`, `n_distractores`), `images/` y
`metadata/` (un JSON por imagen con la lista de objetos). La carpeta generada y el zip no van a git: el
script los regenera idénticos en cerca de un minuto.

## 3. Protocolo común de los 16 notebooks de conteo

Cada notebook se llama `piloto_<benchmark>_<modelo>.ipynb`. Entre modelos solo cambian la instalación, la
carga y `predecir()`; entre benchmarks, solo la carga de datos y el desglose de resultados.

| Aspecto | Valor |
|---|---|
| Entorno | Google Colab Pro, GPU L4, un modelo por sesión |
| Precisión | `bfloat16` en los 4 modelos |
| Decodificación | determinista: `do_sample=False` (temperatura 0 en moondream2) |
| Tope de respuesta | `MAX_NEW_TOKENS = 32` (`max_tokens: 32` en los ajustes de moondream2) |
| Sufijo del prompt | *"Respond with only the integer number, no other words."*, igual en todos |
| Ejecución | una pregunta a la vez, sin hilos ni tiempo máximo por pregunta |
| Calentamiento | 3 llamadas fuera de la muestra antes del loop, que no se guardan: filas reales de CAPTURe no muestreadas, preguntas de TallyQA no muestreadas, las 3 imágenes `calentamiento` de FSC-133 y 3 imágenes dummy de 1024 × 1024 en el sintético |
| Latencia | `torch.cuda.synchronize()` antes y después de cada llamada, medida con `time.perf_counter()` |
| Memoria | VRAM tras la carga y VRAM pico global de la corrida (el pico no se reinicia por pregunta) |
| Por pregunta | `tokens_imagen`, `tokens_generados`, `truncada` (se detuvo por el tope y no porque terminó), más `mosaicos` en InternVL3.5 y `n_crops` en moondream2 |
| Parser | `extraer_entero()`, igual en todos: el primer número en dígitos; si no hay, el primer número escrito en palabras (*zero* a *twenty*, más *none*; *no* no cuenta). Una respuesta sin número queda como `parse_fail` y cuenta como error. |

Cada corrida deja dos archivos:

- `detalle_<benchmark>_<modelo>.csv`: una fila por pregunta, con la respuesta cruda, la predicción, el
  acierto, el error absoluto, el tiempo y las columnas de costo;
- `resultados_<benchmark>_<modelo>.txt`: métricas globales y por tramo o condición, VRAM, GPU, dtype,
  calentamiento, `MAX_NEW_TOKENS`, truncadas, tokens y versión de `transformers`.

## 4. Estructura del repositorio

```
.
├── README.md
├── HIPOTESIS.md                  pregunta de investigación e hipótesis pre-registradas
├── .env.example                  plantilla para HF_TOKEN (copiar como .env)
├── .gitignore
│
├── benchmark_sintetico/
│   ├── 2D_rev.py                 generador vigente del sintético (sección 2.4)
│   ├── 2D.py                     generador del piloto (interfaz Gradio); lo usa explicabilidad
│   └── benchmark_2d_sintetico_lotes_2400_v2.zip   lote v2 de 2D.py; de aquí sale el conjunto de explicabilidad
│
├── pruebas/                      una carpeta por benchmark y una subcarpeta por modelo
│   ├── tallyqa/<modelo>/
│   ├── capture/<modelo>/
│   ├── fsc133/<modelo>/          + muestra_fsc133.csv y mapeo_clases.csv
│   ├── sintetico_rev/<modelo>/
│   ├── explicabilidad/           sección 5
│   └── sintetico/<modelo>/       piloto con 2D.py (referencia histórica)
│
├── dataset/                      scripts y notebooks de descarga (los datos quedan fuera de git)
├── graficos/                     figuras del piloto de la parte 1
└── analisis/                     verificación estadística del piloto
```

Carpetas `<modelo>`: `moondream2`, `qwen2_vl_2b`, `InternVL3_5_1B` y `paligemma2_3b`. Las carpetas
`InternVL2_1B` son del piloto (sección 7).

En `dataset/` solo van a git los scripts y notebooks (`capture.ipynb`, `fsc147.ipynb`, `fsc133.ipynb`, `tallyqa.py`); las
imágenes y anotaciones quedan en local. Tampoco van a git la carpeta de memoria, presentaciones y
bibliografía, ni `pruebas/explicabilidad/conjunto_v2/`, que se obtiene descomprimiendo su zip.

## 5. Explicabilidad (moondream2, exploratoria, ya corrida)

Carpeta `pruebas/explicabilidad/`. El conjunto sale del lote v2 de `2D.py`: 120 preguntas, cada una en 4
versiones de imagen: `c0` (original), `c1` (sin 1 figura objetivo), `c2` (sin 2) y `control` (sin 1 figura
no objetivo). Se corrió con figuras de 35 px (corrida principal) y de 70 px (prueba de escala).

| Archivo | Qué hace | Dónde corre |
|---|---|---|
| `preparar_conjunto.py` / `preparar_conjunto_t70.py` | Arma el conjunto de 35 px (`conjunto_v2.zip`) o de 70 px (`conjunto_t70.zip`) | Local (CPU) |
| `01_conducta_moondream2*.ipynb` | Respuestas en las 4 versiones (oclusión causal, 480 consultas) y localización con `point()` en `c0` | Colab |
| `02_rollout_moondream2*.ipynb` | Attention rollout del encoder visual en 20 imágenes, con controles gris y ruido | Colab |
| `03_gradcam_moondream2*.ipynb` | Grad-CAM y gradiente × entrada respecto del logit del primer token de la respuesta, en 20 preguntas | Colab |
| `analizar_conducta.py`, `analizar_rollout.py`, `analizar_gradcam.py` | Resúmenes por pregunta e imagen (`python <script>.py` para 35 px; `python <script>.py _t70` para 70 px) | Local (CPU) |
| `generar_figuras.py` | Figuras de `resultados/figuras/` | Local (CPU) |
| `explicabilidad_utils.py` | Funciones comunes; reconstruye las máscaras de las figuras con `benchmark_sintetico/2D.py` | — |

Los notebooks leen el zip desde Google Drive (`MyDrive/memoria_explicabilidad/`). Los resultados quedan en
`resultados/35px/` y `resultados/70px/`. Cada corrida tiene su `info_corrida.json` con la revisión del
modelo, las versiones y la GPU.

Esta fase se corrió antes de unificar el protocolo. Usó GPU T4, `transformers` 4.46.3, el sufijo
*"Respond with only the integer number."* y un tope de 16 tokens. Esa corrida exploratoria no se repite; eventuales análisis adicionales sobre
Grad-CAM (como el sanity check de aleatorización) se agregarán aparte.

## 6. Análisis y gráficos (piloto)

`graficos/figuras_parte1.ipynb` (figuras A, B, C, C2, D' y D1' con `tabla_resumen.csv` en `graficos/parte1/`)
y `analisis/estadistica_cap4.py` (verificación de las cifras del borrador v5 de la memoria) corresponden al
piloto. Se reemplazarán por scripts nuevos cuando estén las corridas definitivas en L4; mientras tanto no reflejan el protocolo
de la sección 3.

## 7. Referencia histórica del piloto

- **InternVL2-1B** fue el cuarto modelo del piloto y lo reemplazó InternVL3.5-1B-HF. Sus notebooks y resultados
  quedan en `pruebas/{capture,tallyqa,sintetico}/InternVL2_1B/`.
- **`2D.py` y `pruebas/sintetico/`** son el sintético del piloto: lote v1 de 400 preguntas, sin instrucción de
  formato. Se conservan para comparar con el sintético revisado. `2D.py` y su lote v2 siguen siendo la base
  del conjunto de explicabilidad.
- **Resultados del piloto:** los CSV y TXT que hoy están en `pruebas/capture/<modelo>/` y
  `pruebas/tallyqa/<modelo>/` se obtuvieron con el protocolo anterior (GPU T4, topes y precisión distintos
  entre modelos, tiempo máximo por pregunta y, en CAPTURe, el prompt largo del paper). Se reemplazarán con las
  corridas en L4.
- **OmniSpatial** (razonamiento espacial) salió del alcance de la memoria. Solo queda su notebook de descarga
  en `dataset/omnispatial.ipynb`.

## 8. Reproducibilidad

- Semilla 42 en todos los muestreos y en el generador sintético.
- Revisiones de los checkpoints fijadas en cada notebook (sección 1).
- El token de Hugging Face va en `.env` (ver `.env.example`); `.env` no se sube. Los notebooks traen el marcador
  `TU_TOKEN_DE_HUGGING_FACE`.
- Cada `.txt` de resultados registra la GPU, el dtype y la versión de `transformers` con que se corrió.

## 9. Problemas conocidos

- InternVL3.5-1B-HF no fija la versión de `transformers`: usa la de Colab si es ≥ 4.52.1. La versión real
  queda en el `.txt`.
- El código que seleccionó la muestra de FSC-133 no quedó guardado. La muestra fija es
  `pruebas/fsc133/muestra_fsc133.csv`; `dataset/fsc133.ipynb` comprueba que cumple las reglas y arma el zip a
  partir de ella, pero no la vuelve a sortear.
- Algunas celdas de texto de los notebooks conservan frases del piloto, como "alcanza con una T4 gratuita" o
  "las 50 preguntas". No cambian la ejecución.
- Los scripts de explicabilidad citan un documento de diseño que ya no está en el repositorio.
- `graficos/figuras_parte1.ipynb` lee `pruebas/capture/capture_v2/`, que ya no existe; no corre hasta
  actualizarlo (sección 6).
