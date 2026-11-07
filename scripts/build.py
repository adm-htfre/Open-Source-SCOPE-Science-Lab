#!/usr/bin/env python3
"""Build index.html for the SCOPE Science Lab periodic table.

Data: data/source-PeriodicTableJSON.json (Bowserinator/Periodic-Table-JSON, CC BY-SA 3.0, from Wikipedia)
      data/marathi.json  (Marathi names, SCOPE)      data/local.json (everyday notes + facts, SCOPE)
Run:  python3 scripts/build.py   ->  writes index.html and data/elements.json
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
src = json.loads((ROOT / "data/source-PeriodicTableJSON.json").read_text())["elements"]
mr = json.loads((ROOT / "data/marathi.json").read_text())
loc = json.loads((ROOT / "data/local.json").read_text())

CAT = {
    "alkali metal": "alk", "alkaline earth metal": "ae", "transition metal": "tm",
    "post-transition metal": "ptm", "metalloid": "mtl", "diatomic nonmetal": "nm",
    "polyatomic nonmetal": "nm", "noble gas": "ng", "lanthanide": "lan", "actinide": "act",
}

def r(v, n=3):
    return None if v is None else round(v, n)

out = []
for e in src:
    z = e["number"]
    if z > 118:
        continue
    cat = CAT.get(e["category"], "unk")
    radii = e.get("atomic_radii") or {}
    rad = None
    for k in ("empirical", "calculated"):
        if radii.get(k):
            rad = radii[k][0]
            break
    phase = {"Solid": "S", "Liquid": "L", "Gas": "G"}[e["phase"]]
    if z >= 100:
        phase = "U"  # never made in visible amounts
    out.append({
        "z": z, "s": e["symbol"], "en": e["name"], "mr": mr["names"][str(z)], "mra": mr["alt"].get(str(z)),
        "c": cat, "x": e["xpos"], "y": e["ypos"], "p": e["period"], "g": e["group"] if e["ypos"] <= 7 else None,
        "b": e["block"], "ph": phase, "m": r(e["atomic_mass"]), "eneg": e["electronegativity_pauling"], "dc": e.get("density_g_cm3"),
        "rad": rad, "d": e["density"], "du": e.get("density_unit"), "mp": e["melt"], "bp": e["boil"], "sh": e["shells"],
        "cf": e["electron_configuration_semantic"], "by": e["discovered_by"],
        "sum": e["summary"], "wiki": e["source"],
        "day": loc["everyday"].get(str(z)), "fact": loc["facts"].get(str(z)),
    })

(ROOT / "data/elements.json").write_text(json.dumps(out, ensure_ascii=False, indent=0))
tpl = (ROOT / "scripts/template.html").read_text()
html = tpl.replace("/*DATA*/", json.dumps(out, ensure_ascii=False, separators=(",", ":")))
(ROOT / "index.html").write_text(html)
print(f"{len(out)} elements -> index.html ({len(html)//1024} KB)")
