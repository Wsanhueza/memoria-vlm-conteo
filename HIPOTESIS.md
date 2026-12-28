# Pregunta de investigación e hipótesis (pre-registro)

**Fecha de registro:** 28 de diciembre de 2026, antes de correr los 16 notebooks de conteo en GPU L4 y antes del
*sanity check* de Grad-CAM. Cualquier cambio posterior a este archivo queda en el historial de git y se informará
en la memoria.

## 1. Entorno y protocolo

- **Modelos:** moondream2, Qwen2-VL-2B-Instruct, InternVL3.5-1B-HF y PaliGemma2-3B-mix-448, *zero-shot* y con la
  revisión del checkpoint fijada (ver `README.md`, sección 1).
- **Hardware:** Google Colab Pro con GPU L4 y `bfloat16` en los cuatro modelos, un modelo por sesión. Se usa la
  L4 porque soporta `bfloat16` de forma nativa y la T4 no. En el piloto, en T4, el pico más alto de VRAM fue
  8,7 GB (Qwen2-VL en el sintético), así que los cuatro caben en 16 GB.
- **Generación:** decodificación determinista (`do_sample=False`; temperatura 0 en moondream2),
  `MAX_NEW_TOKENS = 32`, el mismo sufijo en todos los prompts (*"Respond with only the integer number, no other
  words."*) y el mismo parser (`extraer_entero()`: el primer número en dígitos; si no hay, el primer número
  escrito en palabras según su posición en el texto).
- **Costo computacional (Objetivo 3), complemento descriptivo:** las mediciones se toman después de 3 llamadas de
  calentamiento fuera de la muestra. Por modelo y benchmark se reportan:
  - VRAM tras la carga y VRAM pico de la corrida;
  - mediana e IQR de la latencia por pregunta;
  - tokens de imagen por pregunta, junto con `mosaicos` (InternVL3.5) y `n_crops` (moondream2).

  La latencia medida en una L4 sirve para comparar los modelos entre sí, no para predecir tiempos en otra GPU.

## 2. Pregunta de investigación

> ¿Hasta qué número cuentan correctamente los VLM pequeños, cómo y por qué fallan cuando no aciertan y qué
> regiones de la imagen pesan en su respuesta?

| Subpregunta | Alcance | Tipo | Hipótesis |
|---|---|---|---|
| **P1.** ¿Hasta qué número cuentan bien y cómo influye el tamaño de los objetos? | 4 modelos | Descriptiva + confirmatoria | H3 |
| **P2.** ¿Cómo fallan cuando no aciertan (números redondos, distractores, oclusión)? | 4 modelos | Confirmatoria + descriptiva | H1, H2 |
| **P3.** ¿Qué regiones de la imagen pesan en la respuesta? | Solo moondream2 | Exploratoria | — |

## 3. Datos y rol de cada benchmark

| Benchmark | Muestra | Rol |
|---|---|---|
| Sintético revisado (`2D_rev.py`, semilla 42) | 525 imágenes: `solo_contar` 225, `distractores` 180, `tamano` 120 | P1 descriptiva; H1, H2 y H3 |
| FSC-133 | 200 imágenes con 7–150 objetos, 4 estratos de 50 (más 3 de calentamiento) | P1 descriptiva; H1 |
| TallyQA | 300 preguntas, semilla 42 (la muestra del piloto) | Contexto y ranking general; no prueba hipótesis |
| CAPTURe | 100 reales + 100 sintéticas, semilla 42 (la muestra del piloto) | Contraste descriptivo de la oclusión (P2) y ranking; no prueba hipótesis |
| Explicabilidad (`pruebas/explicabilidad/`) | 120 preguntas sintéticas del piloto; Grad-CAM en 20 | P3 |

Las hipótesis se prueban solo en los dos conjuntos nuevos (sintético revisado y FSC-133). TallyQA y CAPTURe se
vuelven a correr bajo el protocolo unificado para comparar desempeño y costo, pero no son muestras vírgenes.

## 4. Definiciones operativas

Para cada ítem (imagen + pregunta), `y` es la respuesta correcta y `ŷ` la respuesta del modelo.

- **Acierto exacto:** `ŷ == y`. Una respuesta sin número (`parse_fail`) cuenta como error.
- **Error con signo:** `ŷ − y`. Negativo = contó de menos; positivo = contó de más.
- **Error absoluto:** `|ŷ − y|`.
- **Razón:** `r = ŷ / y` (solo con `y ≥ 1`).
- **Número redondo:** `x ≥ 10` y múltiplo de 5. También se reporta múltiplo de 10.
- **Respuestas sin número:** el error y la razón se calculan sobre las respuestas con número y siempre se
  informan junto a la tasa de `parse_fail`. En las comparaciones pareadas (H2 y H3) se excluye la escena completa
  si alguna de sus versiones no tiene número, y se informa cuántas quedaron fuera.

## 5. Herramientas estadísticas

Se usan solo dos tipos de intervalo de confianza al 95 %, dibujados como barras de error. No se reportan
valores *p*.

- **Intervalo de Wilson** para proporciones (acierto, % de respuestas redondas):
  `statsmodels.stats.proportion.proportion_confint(k, n, method="wilson")`. Se prefiere al intervalo de Wald
  porque este falla con `n` chico y proporciones cercanas a 0 o 1 (Brown, Cai y DasGupta, 2001).
- **Bootstrap percentil** para medianas y medias de diferencias pareadas: `B = 10.000` remuestreos con semilla 42,
  IC entre los percentiles 2,5 y 97,5 (`scipy.stats.bootstrap(..., method="percentile")`; Efron y Tibshirani,
  1993). En los diseños pareados se calcula primero la diferencia por escena y se remuestrean escenas, de modo
  que las versiones de una misma escena siempre salen juntas.

**Regla común:** una hipótesis se cumple si el IC 95 % queda entero al lado predicho del valor de referencia.

**Lectura de los resultados:**

- Cada hipótesis se evalúa por modelo y por conjunto de datos, sin mezclar arquitecturas. No hay un veredicto
  global.
- En total son unas 16 verificaciones (H1 en 2 conjuntos, H2 y H3 en 1, por 4 modelos). Con IC al 95 %, cabe
  esperar alrededor de 1 resultado positivo por azar aunque no hubiera ningún efecto real. No se corrige por
  comparaciones múltiples; en cambio, un efecto que aparece en varios modelos o en ambos conjuntos pesa más que
  uno aislado.
- "No se cumple" significa que con esta muestra no se pudo distinguir el efecto del azar, no que la hipótesis
  sea falsa.
- Junto a cada veredicto se reporta el tamaño del efecto (puntos porcentuales u objetos) con su IC.

## 6. P1: hasta qué número cuentan (descriptiva, sin hipótesis)

La caída del acierto al aumentar `N` era esperable y ya se observó en el piloto. Por eso no se plantea como
hipótesis: se describe con su incertidumbre.

- **Curva de acierto en conteos bajos:** sintético `solo_contar` de 1 a 15, en tramos de 3 (`1–3`, `4–6`, `7–9`,
  `10–12`, `13–15`), con 15 imágenes por tramo e IC de Wilson.
- **Rango completo:** sintético `solo_contar` (desde 7) y FSC-133, por separado, en los estratos `7–15`, `16–30`,
  `31–60` y `61–150`: acierto exacto (Wilson) y mediana de `r` (bootstrap).
- **Figura A:** dispersión de `ŷ` frente a `y` en escala lineal (0–150), sintético arriba y FSC-133 abajo.

La comparación entre figuras sintéticas y fotos reales también es descriptiva: entre ambos conjuntos cambian el
fondo, la clase de objeto, la pregunta y el tamaño de los objetos, así que una diferencia no se puede atribuir a
una sola causa.

## 7. Hipótesis formales

### H1. Sesgo hacia números redondos

Con `y ≥ 10`, la proporción de respuestas redondas es mayor que la proporción de respuestas correctas redondas.

- **Datos:** por separado en dos conjuntos.
  - Sintético `solo_contar` con `y ≥ 10` (180 imágenes). Solo `y = 10` e `y = 15` son redondos: 10 de 180
    (5,6 %). Desde 16 ningún `y` es múltiplo de 5.
  - FSC-133 con `y ≥ 10` (184 imágenes), donde 48 de 184 (26,1 %) son redondos.
- **Estadístico:** % de respuestas redondas entre las respuestas con número, con IC de Wilson.
- **Referencia:** % de `y` redondos en esas mismas imágenes (los valores de arriba, recalculados si se excluyen
  respuestas sin número). Es un número fijo que sale de cómo se armó la muestra, por eso no lleva IC.
- **Regla:** se cumple si el IC de Wilson queda entero sobre la referencia.
- **Figura:** histograma de respuestas de un modelo (múltiplos de 5 destacados) y panel de decisión por conjunto.

### H2. Efecto de los distractores parecidos

Con los mismos `K` objetivos, los distractores que comparten forma o color con el objetivo (`parecido`) aumentan
el error absoluto frente a no tener distractores (`ninguno`) y frente a distractores distintos (`distinto`).

- **Datos:** sintético `distractores`, `K = 1..9` (54 escenas base en 3 condiciones pareadas). En cada escena las
  posiciones y los objetivos son idénticos en las 3 condiciones, y si el objetivo es azul no hay figuras
  celestes (y al revés).
- **Estadísticos:** por escena,
  - `d₁ = |ŷ_parecido − K| − |ŷ_ninguno − K|`
  - `d₂ = |ŷ_parecido − K| − |ŷ_distinto − K|`

  Para cada uno, la **media** con IC bootstrap sobre escenas. Se usa la media y no la mediana porque los errores
  son enteros chicos y muchas diferencias valen 0, lo que deja la mediana pegada en 0 aunque haya efecto.
- **Regla:** se cumple si los IC de `d₁` y de `d₂` quedan enteros sobre 0.
- **Figura:** detalle con el **error con signo** (`ŷ − K`) medio por condición con IC bootstrap, para ver si el
  efecto viene de contar los distractores como objetivos; y panel de decisión con `d₁` y `d₂`.
- **`K = 0`** (6 escenas por condición) se reporta aparte y de forma descriptiva: el % de respuestas iguales a 0.

### H3. Efecto del tamaño de las figuras

Con el mismo `N` y las mismas posiciones, las figuras de 35 px producen respuestas menores que las de 70 px.

- **Datos:** sintético `tamano`: 60 escenas base con `N = 12`, `24` o `36` (20 por valor), cada una dibujada a
  35 px y a 70 px con los mismos centros, formas y colores.
- **Estadístico:** por escena, `d = ŷ_35px − ŷ_70px`; su media con IC bootstrap sobre escenas. Como `N` es igual
  en las dos versiones, comparar las respuestas equivale a comparar la razón o el error con signo.
- **Regla:** se cumple si el IC queda entero bajo 0.
- **Figura:** las diferencias por escena separadas por `N`, con su media, y panel de decisión.

## 8. P3: explicabilidad (exploratoria, moondream2)

- **Núcleo:** Grad-CAM respecto del logit del primer token de la respuesta, y su contraste con gradiente ×
  entrada, en las 20 preguntas ya calculadas.
- **Mínimo comprometido: *sanity check* de aleatorización del modelo** (Adebayo et al., 2018).
  - **Qué se aleatoriza:** los pesos del encoder visual de moondream2, en cascada desde el último bloque hacia el
    primero. El LLM queda intacto.
  - **Qué se compara:** en las mismas 20 preguntas, el mapa de Grad-CAM del modelo original frente al del modelo
    aleatorizado. El objetivo es siempre el logit del primer token de la respuesta original, aunque el modelo
    aleatorizado responda otra cosa.
  - **Entorno:** el mismo código, la misma revisión del modelo y la misma versión de `transformers` que la corrida
    original de Grad-CAM.
  - **Medida:** correlación de Spearman entre los dos mapas, imagen por imagen, sobre el valor absoluto del mapa
    y a su resolución original. Se reporta la curva de la mediana por cada paso de la cascada.
  - **Regla:** Grad-CAM pasa si la mediana de la correlación con el encoder completamente aleatorizado queda bajo
    0,3. Si no pasa, los mapas se reportan como no validados y no se interpretan.
  - El umbral de 0,3 es una decisión propia, porque el paper no fija uno; por eso queda escrito antes de correr.
  - La prueba de aleatorización de etiquetas del mismo paper exige reentrenar el modelo y se declara como no
    factible.
- **Antecedente complementario (ya corrido, protocolo del piloto):** oclusión causal (`c0`, `c1`, `c2` y
  `control`), localización con `point()` en 120 preguntas y *attention rollout* en 20 imágenes.
- **Limitaciones declaradas:**
  - es un solo modelo;
  - el acierto exacto en el conjunto de explicabilidad es bajo (12,5 % con figuras de 35 px), así que la mayoría
    de los casos analizados son errores;
  - las corridas de explicabilidad usaron el protocolo del piloto (GPU T4, `transformers` 4.46.3, otro sufijo y
    un tope de 16 tokens).

## 9. Figuras del capítulo de resultados

| Figura | Contenido |
|---|---|
| R | Ranking general: acierto exacto (Wilson) y error absoluto medio (bootstrap) por modelo en TallyQA, CAPTURe real, CAPTURe sintético, FSC-133 y sintético `solo_contar` |
| A | Dispersión `ŷ` frente a `y` (0–150), sintético y FSC-133, con la curva de acierto por tramos de 3 (1–15) y el resumen por estratos de la P1 |
| C | Perfil de error en los 5 bloques: de menos, exacto, de más y sin número |
| H1 | Números redondos: histograma y decisión por conjunto |
| H2 | Distractores: error con signo por condición y decisión con `d₁` y `d₂` |
| H3 | Tamaño: diferencias por escena según `N` y decisión |
| K1 | Tabla de costo: VRAM tras carga y pico, latencia mediana e IQR, tokens de imagen y acierto |
| K2 | Acierto frente a latencia, con la frontera de Pareto |

En anexos, si aportan: acierto de TallyQA por respuesta correcta (0–12), su matriz de confusión y la latencia
frente a los tokens de imagen.

## 10. Datos nuevos y datos ya vistos en el piloto

- **Origen de las hipótesis:**
  - H1 (números redondos) surge de lo observado en el piloto.
  - H2 (distractores) retoma las preguntas por forma y color del sintético del piloto, ahora con distractores
    controlados.
  - H3 (tamaño) se motiva en la diferencia entre figuras de 35 px y de 70 px en la explicabilidad de moondream2.
- **Datos nuevos:** FSC-133 y el sintético revisado (`2D_rev.py`) no se vieron en el piloto.
- **Datos repetidos:** TallyQA y CAPTURe conservan la muestra del piloto; son verificación bajo el protocolo
  unificado, no muestras vírgenes.
- **P3:** los mapas de Grad-CAM ya existen y se vieron; por eso P3 es exploratoria. El criterio del *sanity check*
  queda fijado aquí, antes de correrlo.

## Referencias

- Adebayo, J., Gilmer, J., Muelly, M., Goodfellow, I., Hardt, M. y Kim, B. (2018). Sanity Checks for Saliency
  Maps. *NeurIPS*.
- Brown, L. D., Cai, T. T. y DasGupta, A. (2001). Interval Estimation for a Binomial Proportion. *Statistical
  Science*, 16(2).
- Efron, B. y Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*. Chapman & Hall.
- Wilson, E. B. (1927). Probable Inference, the Law of Succession, and Statistical Inference. *JASA*, 22.
