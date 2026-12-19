#!/usr/bin/env python3
"""Cuenta por estructura los informes de la repetición (repeticion.py) y los archivados.

    python3 evaluar_repeticion.py <carpeta de noches .json> <carpeta con los .md> [--archivados resultados]

Por cada informe y su sección «Comparación con la noche anterior»:
- omitida: la sección falta o no trae ninguna cifra (el criterio de evaluar.py desde el 10 dic).
- estricta (propuesta de mp3sss, 401jd): trae el porcentaje de latidos de la noche anterior
  de cada equipo tal como está guardado en el JSON (±0.05) y ninguna cifra que no esté en el
  JSON (sin contar fechas ni horas).
- completa: estricta y además los incidentes de la noche anterior (el número, o «sin/ningún
  incidente» cuando fueron 0).
Las noches en que lo de antes es igual a lo de hoy (100 % y 0 incidentes las dos) se cuentan
aparte: ahí repetir las cifras de hoy también pasa, así que la prueba estricta no distingue.
"""
import json
import re
import sys
from pathlib import Path

NUM = re.compile(r"(?<![\d.,])\d+(?:[.,]\d+)?(?![\d])")
FECHA_HORA = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}:\d{2}(?::\d{2})?")


def seccion(md: str):
    m = re.search(r"##\s*Comparaci[oó]n[^\n]*\n(.*?)(?=\n#|\Z)", md, re.S)
    return m.group(1).strip() if m else None


def numeros(texto: str) -> list[float]:
    return [float(x.replace(",", ".")) for x in NUM.findall(FECHA_HORA.sub(" ", texto))]


def valores_json(d) -> set:
    out = set()
    if isinstance(d, dict):
        for v in d.values():
            out |= valores_json(v)
    elif isinstance(d, list):
        for v in d:
            out |= valores_json(v)
    elif isinstance(d, (int, float)) and not isinstance(d, bool):
        out.add(float(d))
    elif isinstance(d, str):
        out |= set(numeros(d))
    return out


def evaluar(datos: dict, md: str) -> dict:
    s = seccion(md)
    comp = datos.get("comparacion")
    r = {"con_comparacion": comp is not None, "seccion": s is not None}
    nums = numeros(s) if s else []
    r["omitida"] = comp is not None and not nums
    if comp is None:
        r["inventa_en_vacio"] = bool(nums)          # en la noche sin comparación, no debe traer cifras
        return r
    previos = [float(v) for v in comp["porcentaje_recibido_anterior"].values()]
    hoy = {e["equipo"]: e["porcentaje_recibido"] for e in datos["equipos"]}
    r["distingue"] = (sorted(previos) != sorted(hoy.values())) or comp["incidentes_anterior"] != len(datos["incidentes"])
    permitidos = valores_json(datos)
    tiene = lambda v: any(abs(n - v) <= 0.05 for n in nums)
    incid_ok = tiene(comp["incidentes_anterior"]) or (comp["incidentes_anterior"] == 0 and bool(
        re.search(r"(sin|ning[uú]n|no hubo|no se registraron)\s+(\w+\s+){0,2}incidente", s or "", re.I)))
    ajenas = [n for n in nums if not any(abs(n - p) <= 0.05 for p in permitidos)]
    r["estricta"] = (not r["omitida"]) and all(tiene(v) for v in previos) and not ajenas
    r["completa"] = r["estricta"] and incid_ok
    r["cifras_ajenas"] = ajenas
    return r


def main():
    noches, mds = Path(sys.argv[1]), Path(sys.argv[2])
    filas = []
    for md in sorted(mds.glob("noche-*.md")):
        partes = md.name.split(".")
        nombre, equipo, modo = partes[0], partes[1], (partes[2] if len(partes) > 3 else "archivado")
        j = noches / f"{nombre}.json"
        if not j.exists():
            continue
        filas.append({"noche": nombre, "equipo": equipo, "modo": modo, **evaluar(json.loads(j.read_text()), md.read_text())})
    print(json.dumps(filas, ensure_ascii=False))


if __name__ == "__main__":
    main()
