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

## Bug Reporting Pipeline

Users and testers can record and report issues directly from the app:

1. Click the **🐞 Report Bug** (or **🐞 त्रुटी नोंदवा** in Marathi) button in the header.
2. Select whether to include microphone audio to narrate the issue verbally.
3. Click **Start Recording** and choose the screen/window to share.
4. Reproduce the bug. A floating indicator shows live recording status with timer, stop, and cancel controls.
5. Click **Stop & Review** to review the recorded video preview, add an issue title and summary, and choose priority (`Low`, `Medium`, `High 🔥`).
6. Click **Submit to Notion** to create a ticket in Notion containing:
   - Issue title and priority
   - Problem summary
   - Screen and audio recording reference/link
   - Automatic environment telemetry (selected element, color mode, quiz state, language, theme, viewport, screen resolution, user agent)
   - Recent browser console logs and errors

### Running the Bug Server

The repository includes a zero-dependency Python backend server:

```bash
# 1. Copy environment template
cp .env.example .env

# 2. Add your Notion integration token to .env (database ID defaults to Team Tasks):
#    NOTION_TOKEN=secret_...

# 3. Start the server
python3 scripts/bug_server.py
```

- Recordings are stored in `bug-reports/recordings/`.
- Report metadata is stored in `bug-reports/reports/`.
- When `NOTION_TOKEN` is present, tickets are created in Notion automatically.
- If offline or server is stopped, users can download the `.webm` recording and copy a pre-formatted Markdown bug report with one click.
- For batch syncing saved reports to Notion later, run `python3 scripts/sync_bugs_to_notion.py`.
- For serverless deployments (e.g. Vercel), see `api/bug-report.js`.

