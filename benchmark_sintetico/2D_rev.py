"""Generador sintético 2D, versión revisada (independiente de 2D.py).

Tres experimentos, 525 imágenes, una pregunta por imagen:
  1. solo_contar  (225): contar todas las figuras; 4 estratos alineados con FSC-133.
  2. distractores (180): K objetivos en 3 condiciones pareadas (ninguno, distinto, parecido).
  3. tamano       (120): N figuras en 2 versiones pareadas (35 px y 70 px) con los mismos centros.

Uso:  python 2D_rev.py [--salida CARPETA]
"""
import argparse, csv, json, random, shutil
from pathlib import Path
from PIL import Image, ImageDraw

# ── Constantes (mismo estilo visual que 2D.py) ──────────────────────────────
SEMILLA = 42
LIENZO = 1024
FONDO = (200, 200, 200)
BORDE, ANCHO_BORDE = (30, 30, 30), 2
PAD = 4             # margen mínimo entre cajas, en píxeles
INTENTOS = 500      # intentos por figura antes de rendirse
PROMPT_SUFFIX = " Respond with only the integer number, no other words."

COLORES = {
    "rojo": (255, 0, 0), "azul": (0, 0, 255), "verde": (0, 255, 0),
    "amarillo": (255, 255, 0), "morado": (128, 0, 128), "naranjo": (255, 140, 0),
    "rosado": (255, 105, 180), "celeste": (0, 200, 255),
}
FORMAS = ["cuadrado", "circulo", "triangulo", "rombo"]
FORMA_EN = {"cuadrado": "square", "circulo": "circle", "triangulo": "triangle", "rombo": "diamond"}
COLOR_EN = {"rojo": "red", "azul": "blue", "verde": "green", "amarillo": "yellow",
            "morado": "purple", "naranjo": "orange", "rosado": "pink", "celeste": "light blue"}
# "blue" está contenido en "light blue": en el Exp. 2, si el objetivo es azul no hay distractores celestes, y al revés
CHOQUE_COLOR = {"azul": "celeste", "celeste": "azul"}

PREGUNTA_TOTAL = "How many shapes are there in total in the image?" + PROMPT_SUFFIX
ESTRATOS_E1 = {"1-15": list(range(1, 16)), "16-30": [17, 21, 24, 27, 29],
               "31-60": [33, 39, 46, 52, 58], "61-150": [67, 84, 107, 127, 147]}
REPS_E1 = {"1-15": 5, "16-30": 10, "31-60": 10, "61-150": 10}
COLUMNAS = ["id", "experimento", "escena_base", "condicion", "estrato", "image_file", "pregunta",
            "ground_truth", "tamano_px", "n_total", "n_objetivos", "n_distractores"]


def rng_escena(n_exp, escena):
    """Generador propio de cada escena base: depende solo de SEMILLA, del experimento y del índice."""
    return random.Random(SEMILLA * 1_000_000 + n_exp * 10_000 + escena)


def se_solapan(a, b, tam):
    """Dos cajas de lado `tam` centradas en a y b chocan si están a menos de tam + PAD en ambos ejes."""
    return abs(a[0] - b[0]) < tam + PAD and abs(a[1] - b[1]) < tam + PAD


def colocar_cajas(rng, n, tam, ocupados=()):
    """Sortea n centros (cx, cy) de cajas de lado `tam` a PAD px o más del borde, sin chocar entre sí ni con `ocupados`."""
    centros = list(ocupados)
    for _ in range(n):
        for _ in range(INTENTOS):
            c = (rng.randint(PAD, LIENZO - tam - PAD) + tam // 2, rng.randint(PAD, LIENZO - tam - PAD) + tam // 2)
            if not any(se_solapan(c, o, tam) for o in centros):
                centros.append(c)
                break
        else:
            raise RuntimeError(f"No caben {n} figuras de {tam} px tras {INTENTOS} intentos por figura")
    return centros[len(ocupados):]


def objeto(centro, forma, color, rol, tam):
    cx, cy = centro
    return {"forma": forma, "color": color, "rol": rol, "x": cx - tam // 2, "y": cy - tam // 2,
            "cx": cx, "cy": cy, "tamano_px": tam}


def dibujar_escena(objetos):
    img = Image.new("RGB", (LIENZO, LIENZO), FONDO)
    d = ImageDraw.Draw(img)
    for o in objetos:
        x, y, s = o["x"], o["y"], o["tamano_px"]
        estilo = {"fill": COLORES[o["color"]], "outline": BORDE, "width": ANCHO_BORDE}
        if o["forma"] == "cuadrado":
            d.rectangle([x, y, x + s, y + s], **estilo)
        elif o["forma"] == "circulo":
            d.ellipse([x, y, x + s, y + s], **estilo)
        elif o["forma"] == "triangulo":
            d.polygon([(x + s / 2, y), (x, y + s), (x + s, y + s)], **estilo)
        else:  # rombo
            d.polygon([(x + s / 2, y), (x + s, y + s / 2), (x + s / 2, y + s), (x, y + s / 2)], **estilo)
    return img


def fila(id_, exp, escena, condicion, estrato, pregunta, gt, tam, objetos, params):
    """Una imagen: fila del manifiesto + objetos y parámetros para el JSON."""
    n_obj = sum(o["rol"] == "objetivo" for o in objetos)
    return {"id": id_, "experimento": exp, "escena_base": escena, "condicion": condicion,
            "estrato": estrato, "image_file": f"images/{id_}.png", "pregunta": pregunta,
            "ground_truth": gt, "tamano_px": tam, "n_total": len(objetos), "n_objetivos": n_obj,
            "n_distractores": len(objetos) - n_obj, "_objetos": objetos, "_params": params}


def exp1_solo_contar():
    filas, escena = [], 0
    for estrato, valores in ESTRATOS_E1.items():
        for n in valores:
            for _ in range(REPS_E1[estrato]):
                rng = rng_escena(1, escena)
                objs = [objeto(c, rng.choice(FORMAS), rng.choice(list(COLORES)), "objetivo", 50)
                        for c in colocar_cajas(rng, n, 50)]
                filas.append(fila(f"e1_{escena:03d}", "solo_contar", escena, "unica", estrato,
                                  PREGUNTA_TOTAL, n, 50, objs, {"n": n}))
                escena += 1
    return filas


def distractores(rng, condicion, forma_obj, color_obj, n_mismo_color):
    """15 pares (forma, color) de distractor; ninguno coincide con el objetivo en ambas cosas."""
    otras_formas = [f for f in FORMAS if f != forma_obj]
    otros_colores = [c for c in COLORES if c != color_obj and c != CHOQUE_COLOR.get(color_obj)]
    if condicion == "distinto":
        return [(rng.choice(otras_formas), rng.choice(otros_colores)) for _ in range(15)]
    pares = ([(rng.choice(otras_formas), color_obj) for _ in range(n_mismo_color)]
             + [(forma_obj, rng.choice(otros_colores)) for _ in range(15 - n_mismo_color)])
    rng.shuffle(pares)
    return pares


def exp2_distractores():
    filas = []
    for escena in range(60):
        rng = rng_escena(2, escena)
        k = escena // 6
        forma_obj, color_obj = rng.choice(FORMAS), rng.choice(list(COLORES))
        centros = colocar_cajas(rng, k + 15, 50)
        objetivos = [objeto(c, forma_obj, color_obj, "objetivo", 50) for c in centros[:k]]
        n_mismo_color = 8 if escena % 2 == 0 else 7   # 15 es impar: se alterna 8/7 entre escenas
        pregunta = f"How many {COLOR_EN[color_obj]} {FORMA_EN[forma_obj]}s are there in the image?" + PROMPT_SUFFIX
        params = {"k": k, "forma_obj": forma_obj, "color_obj": color_obj, "n_mismo_color_parecido": n_mismo_color}
        for condicion in ["ninguno", "distinto", "parecido"]:
            objs = list(objetivos)
            if condicion != "ninguno":
                pares = distractores(rng, condicion, forma_obj, color_obj, n_mismo_color)
                objs += [objeto(c, f, col, "distractor", 50) for c, (f, col) in zip(centros[k:], pares)]
            filas.append(fila(f"e2_{escena:03d}_{condicion}", "distractores", escena, condicion, "",
                              pregunta, k, 50, objs, params))
    return filas


def exp3_tamano():
    filas = []
    for escena in range(60):
        rng = rng_escena(3, escena)
        n = [12, 24, 36][escena // 20]
        # Los centros se sortean con cajas de 70 px: así tampoco chocan en la versión de 35 px.
        base = [(c, rng.choice(FORMAS), rng.choice(list(COLORES))) for c in colocar_cajas(rng, n, 70)]
        for tam in [35, 70]:
            objs = [objeto(c, f, col, "objetivo", tam) for c, f, col in base]
            filas.append(fila(f"e3_{escena:03d}_{tam}px", "tamano", escena, f"{tam}px", "",
                              PREGUNTA_TOTAL, n, tam, objs, {"n": n, "tamano_colocacion_px": 70}))
    return filas


def guardar(filas, salida):
    (salida / "images").mkdir(parents=True, exist_ok=True)   # los ids son fijos: una corrida nueva sobrescribe
    (salida / "metadata").mkdir(exist_ok=True)
    for f in filas:
        dibujar_escena(f["_objetos"]).save(salida / f["image_file"])
        meta = {k: f[k] for k in COLUMNAS} | {"parametros": f["_params"], "lienzo": LIENZO, "pad": PAD,
                                               "semilla": SEMILLA, "objetos": f["_objetos"]}
        (salida / "metadata" / f"{f['id']}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(salida / "manifiesto.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNAS)
        w.writeheader()
        w.writerows({k: f[k] for k in COLUMNAS} for f in filas)
    return Path(shutil.make_archive(str(salida), "zip", salida))


def verificar_dataset(salida):
    """Relee lo guardado en disco y comprueba el diseño con assert."""
    with open(salida / "manifiesto.csv", encoding="utf-8") as fh:
        filas = list(csv.DictReader(fh))
    metas = {f["id"]: json.loads((salida / "metadata" / f"{f['id']}.json").read_text(encoding="utf-8")) for f in filas}
    por_exp = {e: sum(f["experimento"] == e for f in filas) for e in ["solo_contar", "distractores", "tamano"]}
    assert len(filas) == 525 and por_exp == {"solo_contar": 225, "distractores": 180, "tamano": 120}, por_exp
    assert all((salida / f["image_file"]).exists() for f in filas), "falta algún PNG"
    assert all(f["pregunta"].endswith(PROMPT_SUFFIX) for f in filas)

    for f in filas:  # 2. cero solapamiento, figuras dentro del lienzo y respuesta correcta
        objs = metas[f["id"]]["objetos"]
        for i, a in enumerate(objs):
            s = a["tamano_px"]
            assert PAD <= a["x"] and a["x"] + s <= LIENZO - PAD and PAD <= a["y"] and a["y"] + s <= LIENZO - PAD, f["id"]
            assert not any(se_solapan((a["cx"], a["cy"]), (b["cx"], b["cy"]), s) for b in objs[i + 1:]), f["id"]
        p = metas[f["id"]]["parametros"]
        n_ok = (sum(o["forma"] == p["forma_obj"] and o["color"] == p["color_obj"] for o in objs)
                if f["experimento"] == "distractores" else len(objs))
        assert n_ok == int(f["ground_truth"]), f["id"]
        for o in (x for x in objs if x["rol"] == "distractor"):  # tipo de distractor según la condición
            iguales = (o["forma"] == p["forma_obj"]) + (o["color"] == p["color_obj"])
            assert iguales == (0 if f["condicion"] == "distinto" else 1), f["id"]

    def objetivos(id_):
        return [(o["x"], o["y"], o["forma"], o["color"]) for o in metas[id_]["objetos"] if o["rol"] == "objetivo"]

    for f in (x for x in filas if x["experimento"] == "distractores"):  # 2b. Exp. 2: sin el color que choca con el objetivo
        p = metas[f["id"]]["parametros"]
        choque = CHOQUE_COLOR.get(p["color_obj"])
        assert all(o["color"] != choque for o in metas[f["id"]]["objetos"]), f["id"]

    for e in range(60):  # 3. Exp. 2: mismos objetivos en las 3 condiciones
        assert objetivos(f"e2_{e:03d}_ninguno") == objetivos(f"e2_{e:03d}_distinto") == objetivos(f"e2_{e:03d}_parecido")
    for e in range(60):  # 4. Exp. 3: mismos centros, formas y colores en 35 y 70 px
        a, b = (metas[f"e3_{e:03d}_{t}px"]["objetos"] for t in (35, 70))
        assert [(o["cx"], o["cy"], o["forma"], o["color"]) for o in a] == [(o["cx"], o["cy"], o["forma"], o["color"]) for o in b]

    print(f"OK: {len(filas)} imágenes {por_exp}")
    print(f"OK: 0 solapamientos (pad = {PAD} px), todas a {PAD} px o más del borde y con la respuesta correcta")
    print("OK: distractores distintos sin forma ni color del objetivo; parecidos con exactamente uno de los dos")
    print("OK: Exp. 2, si el objetivo es azul (blue) no hay celeste (light blue) en la escena, y al revés")
    print("OK: Exp. 2, objetivos idénticos en ninguno / distinto / parecido (60 escenas)")
    print("OK: Exp. 3, centros, formas y colores idénticos en 35 px y 70 px (60 escenas)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", default=Path(__file__).parent / "benchmark_2d_sintetico_rev", type=Path)
    args = ap.parse_args()
    filas = exp1_solo_contar() + exp2_distractores() + exp3_tamano()
    zip_path = guardar(filas, args.salida)
    print(f"Guardado: {args.salida} y {zip_path}")
    verificar_dataset(args.salida)


if __name__ == "__main__":
    main()
