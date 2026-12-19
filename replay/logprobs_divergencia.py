#!/usr/bin/env python3
"""En las noches en que la Pi y el N100 escribieron distinto con la misma entrada, busca el
primer token en que se separan y compara los dos más probables en ese paso, en cada equipo.

    python3 logprobs_divergencia.py <carpeta con los .logprobs.json de los dos equipos> [modo]

Si en ese paso los dos candidatos están casi empatados (margen de logprob chico) y cada
equipo eligió uno distinto, la separación cabe en el ruido numérico (orden de acumulación),
como propuso mp3sss (401jd). Si el margen es grande, no.
"""
import json
import sys
from pathlib import Path

carpeta = Path(sys.argv[1])
modo = sys.argv[2] if len(sys.argv) > 2 else "original"
equipos = ("pios", "israel-MINI-N100C")
out = []
for f in sorted(carpeta.glob(f"noche-*.pios.{modo}.logprobs.json")):
    nombre = f.name.split(".")[0]
    g = carpeta / f"{nombre}.israel-MINI-N100C.{modo}.logprobs.json"
    if not g.exists():
        continue
    a, b = json.loads(f.read_text())["tokens"], json.loads(g.read_text())["tokens"]
    k = next((i for i, (x, y) in enumerate(zip(a, b)) if x["t"] != y["t"]), None)
    if k is None:
        out.append({"noche": nombre, "iguales": len(a) == len(b), "tokens": [len(a), len(b)]})
        continue
    def paso(x):
        top = x["top"]
        return {"elegido": x["t"], "lp": round(x["lp"], 4), "top2": [[t, round(l, 4)] for t, l in top],
                "margen": round(top[0][1] - top[1][1], 4) if len(top) > 1 else None}
    contexto = "".join(x["t"] for x in a[max(0, k - 12):k])
    out.append({"noche": nombre, "token": k, "contexto": contexto, "pi": paso(a[k]), "n100": paso(b[k]),
                "tokens": [len(a), len(b)]})
print(json.dumps(out, ensure_ascii=False, indent=1))
