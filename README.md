# Open Source SCOPE - Science Lab

Interactive science teaching tools for SCOPE school (Yerala Project Society, Jalihal), in the same paper-and-highlighter style as the [Geography Lab](https://github.com/adm-htfre/Open-Source-SCOPE-Geography-Lab). Open `index.html` in any browser: it is one self-contained file, so it works offline and can be hosted on GitHub Pages.

Give it a shot here - https://adm-htfre.github.io/Open-Source-SCOPE-Science-Lab/

## Periodic table (`index.html`)

- All 118 elements, with group and period numbers, and the lanthanide/actinide rows below.
- **Colour by**: family, metal / non-metal / metalloid, state at 25 °C, s/p/d/f block, valency (main groups), everyday use, atomic mass, atomic radius, electronegativity, density (log scale), melting point. Click a legend item to pick out one family.
- **Element card**: symbol ring, English and Marathi names, Bohr diagram of electron shells (K L M N…), electron configuration, key numbers, an everyday note from around Jalihal / Sangli, Mendeleev facts, and trend bars down the group and across the period.
- **Quiz mode**: ten questions (find an element by name, atomic number, group + period, or family), three levels (1–20, 1–36, all 118). Names, numbers and colours are hidden during the quiz.
- English / मराठी switch (Devanagari numerals in Marathi), light/dark, keyboard arrow navigation, search by symbol, number or name.

## Data

| What | Source | Licence |
|---|---|---|
| Element properties and English summaries | [Periodic-Table-JSON](https://github.com/Bowserinator/Periodic-Table-JSON) by Bowserinator (commit a78c7a4, Oct 2026), compiled from Wikipedia | CC BY-SA 3.0 (see `data/LICENSE-data.md`) |
| Marathi names | `data/marathi.json`, written for SCOPE in Balbharati style | — |
| Everyday notes and facts | `data/local.json`, written for SCOPE | — |

Notes: melting/boiling points are converted from kelvin; elements 100–118 are shown as "state not known" because they have never been made in visible amounts. **Teachers: please check the Marathi names against the Grade 9–10 Marathi-medium Science books and correct `data/marathi.json`.**

## Build

```
python3 scripts/build.py   # reads data/*.json + scripts/template.html, writes index.html and data/elements.json
```
