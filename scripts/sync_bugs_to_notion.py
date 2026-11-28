#!/usr/bin/env python3
"""Sync locally recorded bug reports to Notion.

Reads all JSON bug reports from bug-reports/reports/ that have not yet
been submitted to Notion, creates pages in the configured Notion database,
and updates the reports with their Notion URLs.

Usage:
    python3 scripts/sync_bugs_to_notion.py
"""

import sys
import os
import json
import urllib.request
import urllib.error
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BUG_DIR = ROOT_DIR / "bug-reports"
REPORTS_DIR = BUG_DIR / "reports"
ENV_FILE = ROOT_DIR / ".env"


def load_env():
    env_vars = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env_vars[k.strip()] = v.strip().strip("'\"")
    return env_vars


ENV_CONFIG = load_env()
NOTION_TOKEN = os.environ.get("NOTION_TOKEN") or ENV_CONFIG.get("NOTION_TOKEN", "")
NOTION_DATABASE_ID = (
    os.environ.get("NOTION_DATABASE_ID")
    or ENV_CONFIG.get("NOTION_DATABASE_ID", "f4256f023e7742ffb8dedf6c40656478")
)


def sync_report(report_path):
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("notion_url"):
        print(f"✓ Already synced: {report['id']} -> {report['notion_url']}")
        return True

    title = report.get("title", "Untitled Bug")
    summary = report.get("summary", "")
    priority = report.get("priority", "Medium")
    diagnostics = report.get("diagnostics", {})
    recording_file = report.get("recording_file", "")

    url = "https://api.notion.com/v1/pages"
    clean_db_id = NOTION_DATABASE_ID.replace("-", "")

    headers = {
        "Authorization": f"Bearer {NOTION_TOKEN}",
        "Content-Type": "application/json",
        "Notion-Version": "2022-06-28",
    }

    diag_blocks = []
    if isinstance(diagnostics, dict):
        for k, v in diagnostics.items():
            if k == "recent_console_errors":
                continue
            diag_blocks.append({
                "object": "block",
                "type": "bulleted_list_item",
                "bulleted_list_item": {
                    "rich_text": [
                        {"type": "text", "text": {"content": f"{k}: ", "link": None}, "annotations": {"bold": True}},
                        {"type": "text", "text": {"content": str(v)[:200]}},
                    ]
                },
            })

    children = [
        {
            "object": "block",
            "type": "callout",
            "callout": {
                "icon": {"emoji": "🐞"},
                "rich_text": [{"type": "text", "text": {"content": f"Bug reported from SCOPE Science Lab ({report['id']})"}}],
            },
        },
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": [{"type": "text", "text": {"content": "Summary"}}]},
        },
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {"rich_text": [{"type": "text", "text": {"content": summary or "No summary provided."}}]},
        },
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": [{"type": "text", "text": {"content": "Recording"}}]},
        },
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {"rich_text": [{"type": "text", "text": {"content": f"📹 Saved recording: {recording_file}"}}]},
        },
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": [{"type": "text", "text": {"content": "Diagnostics"}}]},
        },
    ] + diag_blocks

    payload = {
        "parent": {"database_id": clean_db_id},
        "icon": {"type": "emoji", "emoji": "🐞"},
        "properties": {
            "Name": {"title": [{"type": "text", "text": {"content": f"[Bug] {title}"}}]},
            "Priority": {"select": {"name": priority if priority in ["Low", "Medium", "High 🔥"] else "Medium"}},
            "Status": {"select": {"name": "To Do"}},
        },
        "children": children[:100],
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            notion_url = data.get("url")
            report["notion_url"] = notion_url
            report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
            print(f"🚀 Synced {report['id']} -> {notion_url}")
            return True
    except Exception as e:
        print(f"❌ Failed to sync {report['id']}: {e}")
        return False


def main():
    if not NOTION_TOKEN:
        print("❌ Error: NOTION_TOKEN is not set.")
        print("Set it in .env or as an environment variable.")
        sys.exit(1)

    reports = sorted(REPORTS_DIR.glob("*.json"))
    if not reports:
        print(f"No bug reports found in {REPORTS_DIR}")
        return

    print(f"Found {len(reports)} bug report(s). Syncing with Notion...")
    successes = 0
    for r in reports:
        if sync_report(r):
            successes += 1

    print(f"\nDone: {successes}/{len(reports)} synced.")


if __name__ == "__main__":
    main()
