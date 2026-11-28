# Handoff
Updated: 2026-11-14 00:49 by Antigravity

## Goal
Create bug reporting pipeline for Open-Source-SCOPE-Science-Lab with screen/audio recording and Notion ticket creation.

## State
Finished and verified:
- UI in `scripts/template.html` and `index.html` with record button, floating indicator, and review modal.
- Screen recording and microphone mixing via Web Audio and MediaRecorder.
- Diagnostics collection (element, mode, quiz, theme, lang, resolution, console errors).
- Zero-dependency Python server `scripts/bug_server.py` with CORS, file saving, and Notion REST API creation.
- Offline and local fallback to download `.webm` recording and copy markdown.
- Batch sync tool `scripts/sync_bugs_to_notion.py` and serverless handler `api/bug-report.js`.
- `.env.example`, `.gitignore`, and `README.md` updated.

## Next step
Set `NOTION_TOKEN` in `.env` and start `python3 scripts/bug_server.py`. Open `index.html` in browser to test live recording.

## Decisions and gotchas
- Maintained offline-first architecture for SCOPE Science Lab.
- Added microphone mixing via `AudioContext` so users can narrate bugs verbally.
- Used Notion database `f4256f023e7742ffb8dedf6c40656478` (`Team Tasks`).
- Recordings save locally to `bug-reports/recordings/` to prevent data loss if the Notion API is unreachable.

## Run and test
```bash
python3 scripts/build.py
python3 scripts/bug_server.py --port 8787
open index.html
```
