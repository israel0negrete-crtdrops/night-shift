#!/usr/bin/env python3
"""Repite noches archivadas sin conexión, con decodificación codiciosa, y guarda los logprobs.

    python3 repeticion.py <salida> <original|sin_frase> noche-1.json noche-2.json ...

Lo propuso mp3sss en dev.to (401jd, 18 dic 2026):
- sin_frase: las noches archivadas con el prompt actual de la Pi (sin la frase hecha), en
  cada equipo, incluida la noche que no traía comparación (20 oct). Así seis noches son 57.
- original: el prompt de antes en las 8 noches en que la Pi y el N100 discreparon (20 oct–3 dic),
  con los dos tokens más probables en cada paso, para ver si la diferencia cae dentro del ruido
  numérico (orden de acumulación).
Mismo modelo y opciones que redactor.py (gemma3:4b, temperatura 0, semilla 42, num_ctx 8192).
No toca los informes de la mañana: escribe en <salida>/<noche>.<equipo>.<modo>.md y .logprobs.json.
Si el archivo ya existe, lo salta (se puede reanudar).
"""
import json
import socket
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(1, str(Path(__file__).resolve().parent.parent / "bin"))   # en el repositorio, redactor.py vive en bin/
import redactor as R  # noqa: E402


def main():
    salida, modo, entradas = Path(sys.argv[1]), sys.argv[2], sys.argv[3:]
    assert modo in ("original", "sin_frase")
    salida.mkdir(parents=True, exist_ok=True)
    equipo = socket.gethostname()
    instr = R.INSTRUCCIONES if modo == "original" else R.INSTRUCCIONES.replace(R.FRASE_HECHA, R.SIN_FRASE_HECHA)
    for e in entradas:
        nombre = Path(e).stem
        md = salida / f"{nombre}.{equipo}.{modo}.md"
        if md.exists():
            continue
        datos = json.loads(Path(e).read_text())
        cuerpo = json.dumps({"model": R.MODELO, "prompt": instr + json.dumps(datos, ensure_ascii=False, indent=1),
                             "stream": False, "options": R.OPCIONES, "logprobs": True, "top_logprobs": 2}).encode()
        t0 = time.time()
        pet = urllib.request.Request(R.OLLAMA, data=cuerpo, headers={"Content-Type": "application/json"})
        r = json.load(urllib.request.urlopen(pet, timeout=3600))
        lp = [{"t": x["token"], "lp": x["logprob"], "top": [[y["token"], y["logprob"]] for y in x.get("top_logprobs", [])]}
              for x in r.get("logprobs", [])]
        (salida / f"{nombre}.{equipo}.{modo}.logprobs.json").write_text(json.dumps(
            {"equipo": equipo, "modo": modo, "segundos": round(time.time() - t0, 1), "tokens": lp}, ensure_ascii=False))
        md.write_text(r["response"].strip() + "\n")
        print(nombre, modo, round(time.time() - t0, 1), "s", flush=True)


if __name__ == "__main__":
    main()
