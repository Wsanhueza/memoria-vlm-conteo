# ============================================================
# 2) TallyQA (Visual Genome) — vía cs.stanford.edu (patrón histórico VG)
# ============================================================
import requests, os

BASE = "https://cs.stanford.edu/people/rak248"
targets = [
    "VG_100K/2327715.jpg",     # outlier / fallo que uso en el deck
    "VG_100K/2375785.jpg",     # candidatas para el ejemplo de acierto
    "VG_100K_2/2413115.jpg",
    "VG_100K/2321325.jpg",
]
os.makedirs("tallyqa_imgs", exist_ok=True)
for rel in targets:
    url = f"{BASE}/{rel}"
    out = os.path.join("tallyqa_imgs", rel.replace("/", "_"))
    r = requests.get(url, timeout=30)
    if r.status_code == 200:
        with open(out, "wb") as f: f.write(r.content)
        print("OK:", rel, "->", out)
    else:
        print("FALLO", r.status_code, rel)