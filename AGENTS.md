# Open Source SCOPE Science Lab - Project Instructions

Interactive science teaching tools for SCOPE school (Yerala Project Society, Jalihal).
Single self-contained HTML file application (`index.html`), hosted on GitHub Pages or run locally.

## Project Architecture
- `scripts/template.html`: Source HTML template containing paper-and-highlighter CSS styles and UI logic.
- `data/*.json`: Element data, Marathi translations (`marathi.json`), and local notes (`local.json`).
- `scripts/build.py`: Injects element data into `template.html` to generate `index.html`.
- `scripts/bug_server.py`: Zero-dependency Python backend server to receive bug reports and create Notion tickets.
- `scripts/sync_bugs_to_notion.py`: CLI script to sync locally recorded bug reports to Notion.
- `api/bug-report.js`: Serverless handler for Vercel/Cloudflare deployments.
- `bug-reports/`: Local storage for recordings (`.webm`) and metadata (`.json`).

## How to Build and Run
```bash
# Build index.html
python3 scripts/build.py

# Run bug reporting backend server
python3 scripts/bug_server.py --port 8787

# Sync saved reports to Notion
python3 scripts/sync_bugs_to_notion.py
```

## Conventions
- Maintain bilingual support (English and Marathi) across all features and UI elements.
- Match SCOPE paper-and-highlighter aesthetic (CSS variables `--paper`, `--card`, `--ink`, `--hl`, `--blue`, `--red`, `--shadow`).
- Avoid adding external front-end dependencies to keep `index.html` self-contained and offline-compatible.
