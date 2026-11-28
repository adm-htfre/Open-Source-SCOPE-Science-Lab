#!/usr/bin/env python3
"""Bug reporting backend server for SCOPE Science Lab.

Receives screen & audio recordings with diagnostics from index.html,
saves them locally in bug-reports/, and creates Notion tickets in the
configured Notion database.

Zero external dependencies - runs with standard library Python 3.
Usage:
    python3 scripts/bug_server.py [--port 8787] [--host 0.0.0.0]
"""

import sys
import os
import json
import uuid
import datetime
import urllib.request
import urllib.error
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler

# Paths
ROOT_DIR = Path(__file__).resolve().parent.parent
BUG_DIR = ROOT_DIR / "bug-reports"
RECORDINGS_DIR = BUG_DIR / "recordings"
REPORTS_DIR = BUG_DIR / "reports"
ENV_FILE = ROOT_DIR / ".env"

RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def load_env():
    """Load key-value pairs from .env if present."""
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
DEFAULT_PORT = int(os.environ.get("PORT", 8787))


def parse_multipart_form(body_bytes, boundary):
    """Parse multipart/form-data payload into fields and files."""
    delimiter = b"--" + boundary.encode("utf-8")
    parts = body_bytes.split(delimiter)
    fields = {}
    files = {}

    for part in parts:
        part = part.strip()
        if not part or part == b"--":
            continue

        if b"\r\n\r\n" in part:
            raw_headers, raw_body = part.split(b"\r\n\r\n", 1)
        elif b"\n\n" in part:
            raw_headers, raw_body = part.split(b"\n\n", 1)
        else:
            continue

        # Strip trailing boundary newline if present
        if raw_body.endswith(b"\r\n"):
            raw_body = raw_body[:-2]
        elif raw_body.endswith(b"\n"):
            raw_body = raw_body[:-1]

        header_lines = raw_headers.decode("utf-8", errors="replace").splitlines()
        content_disp = ""
        content_type = "text/plain"

        for line in header_lines:
            if ":" in line:
                hn, hv = line.split(":", 1)
                hn = hn.strip().lower()
                hv = hv.strip()
                if hn == "content-disposition":
                    content_disp = hv
                elif hn == "content-type":
                    content_type = hv

        # Parse name and filename from Content-Disposition
        name = None
        filename = None
        for item in content_disp.split(";"):
            item = item.strip()
            if item.startswith("name="):
                name = item[5:].strip('"')
            elif item.startswith("filename="):
                filename = item[9:].strip('"')

        if not name:
            continue

        if filename:
            files[name] = {
                "filename": filename,
                "content_type": content_type,
                "data": raw_body,
            }
        else:
            fields[name] = raw_body.decode("utf-8", errors="replace")

    return fields, files


def create_notion_ticket(title, summary, priority, diagnostics, recording_name, server_origin):
    """Create a page in the Notion database via official REST API."""
    if not NOTION_TOKEN:
        return None, "NOTION_TOKEN is not configured"

    clean_db_id = NOTION_DATABASE_ID.replace("-", "")
    url = "https://api.notion.com/v1/pages"

    headers = {
        "Authorization": f"Bearer {NOTION_TOKEN}",
        "Content-Type": "application/json",
        "Notion-Version": "2022-06-28",
    }

    # Format diagnostics items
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

    # Prepare video link or local server URL
    video_url = f"{server_origin}/recordings/{recording_name}"

    children = [
        {
            "object": "block",
            "type": "callout",
            "callout": {
                "icon": {"emoji": "🐞"},
                "rich_text": [
                    {
                        "type": "text",
                        "text": {
                            "content": f"Bug reported from SCOPE Science Lab at {datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}"
                        },
                    }
                ],
            },
        },
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {
                "rich_text": [{"type": "text", "text": {"content": "Problem Summary"}}]
            },
        },
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [{"type": "text", "text": {"content": summary or "No summary provided."}}]
            },
        },
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {
                "rich_text": [{"type": "text", "text": {"content": "Screen & Audio Recording"}}]
            },
        },
        {
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [
                    {"type": "text", "text": {"content": "📹 Recording file: ", "link": None}, "annotations": {"bold": True}},
                    {"type": "text", "text": {"content": recording_name, "link": {"url": video_url} if server_origin.startswith("http") else None}},
                ]
            },
        },
        {
            "object": "block",
            "type": "heading_2",
            "heading_2": {
                "rich_text": [{"type": "text", "text": {"content": "Environment Diagnostics"}}]
            },
        },
    ]

    children.extend(diag_blocks)

    # Console errors if present
    if isinstance(diagnostics, dict) and diagnostics.get("recent_console_errors"):
        console_txt = "\n".join(
            f"[{c.get('time','')}] {c.get('type','').upper()}: {c.get('text','')}"
            for c in diagnostics["recent_console_errors"]
        )
        if console_txt:
            children.extend([
                {
                    "object": "block",
                    "type": "heading_2",
                    "heading_2": {
                        "rich_text": [{"type": "text", "text": {"content": "Recent Console Errors"}}]
                    },
                },
                {
                    "object": "block",
                    "type": "code",
                    "code": {
                        "language": "plain text",
                        "rich_text": [{"type": "text", "text": {"content": console_txt[:1800]}}],
                    },
                },
            ])

    # Validate priority option
    priority_name = priority if priority in ["Low", "Medium", "High 🔥"] else "Medium"

    payload = {
        "parent": {"database_id": clean_db_id},
        "icon": {"type": "emoji", "emoji": "🐞"},
        "properties": {
            "Name": {
                "title": [{"type": "text", "text": {"content": f"[Bug] {title}"}}]
            },
            "Priority": {
                "select": {"name": priority_name}
            },
            "Status": {
                "select": {"name": "To Do"}
            },
        },
        "children": children[:100],  # Notion max 100 children per create request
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
            return data.get("url"), None
    except urllib.error.HTTPError as e:
        err_msg = e.read().decode("utf-8", errors="replace")
        return None, f"Notion API error ({e.code}): {err_msg}"
    except Exception as e:
        return None, f"Network error: {str(e)}"


class BugReportHandler(BaseHTTPRequestHandler):
    def _send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self):
        # Health check endpoint
        if self.path == "/health" or self.path == "/api/health":
            self.send_response(200)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            resp = {
                "status": "ok",
                "notion_configured": bool(NOTION_TOKEN),
                "database_id": NOTION_DATABASE_ID,
                "recordings_dir": str(RECORDINGS_DIR),
            }
            self.wfile.write(json.dumps(resp).encode("utf-8"))
            return

        # Serve saved recordings
        if self.path.startswith("/recordings/"):
            filename = Path(self.path[len("/recordings/"):].split("?")[0]).name
            file_path = RECORDINGS_DIR / filename
            if file_path.exists() and file_path.is_file():
                self.serve_file(file_path, "video/webm")
                return
            else:
                self.send_error(404, "Recording not found")
                return

        self.send_error(404, "Endpoint not found")

    def serve_file(self, file_path, content_type):
        """Serve file with HTTP Range support for media players."""
        file_size = file_path.stat().st_size
        range_header = self.headers.get("Range")

        if range_header:
            # Simple Range: bytes=start-end
            try:
                range_match = range_header.strip().lower()
                if range_match.startswith("bytes="):
                    parts = range_match[6:].split("-")
                    start = int(parts[0]) if parts[0] else 0
                    end = int(parts[1]) if parts[1] else file_size - 1
                    end = min(end, file_size - 1)
                    length = end - start + 1

                    self.send_response(206)
                    self._send_cors_headers()
                    self.send_header("Content-Type", content_type)
                    self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
                    self.send_header("Content-Length", str(length))
                    self.send_header("Accept-Ranges", "bytes")
                    self.end_headers()

                    with open(file_path, "rb") as f:
                        f.seek(start)
                        self.wfile.write(f.read(length))
                    return
            except Exception:
                pass

        self.send_response(200)
        self._send_cors_headers()
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(file_size))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()

        with open(file_path, "rb") as f:
            self.wfile.write(f.read())

    def do_POST(self):
        if self.path != "/api/bug-report":
            self.send_error(404, "Not found")
            return

        content_type = self.headers.get("Content-Type", "")
        content_length = int(self.headers.get("Content-Length", 0))

        if not content_type.startswith("multipart/form-data") or "boundary=" not in content_type:
            self.send_response(400)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Content-Type must be multipart/form-data with boundary"}).encode("utf-8"))
            return

        boundary = content_type.split("boundary=")[1].strip().split(";")[0]
        body = self.rfile.read(content_length)

        try:
            fields, files = parse_multipart_form(body, boundary)
        except Exception as e:
            self.send_response(400)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": f"Failed to parse form: {str(e)}"}).encode("utf-8"))
            return

        title = fields.get("title", "Untitled Bug").strip()
        summary = fields.get("summary", "").strip()
        priority = fields.get("priority", "Medium").strip()
        diagnostics_raw = fields.get("diagnostics", "{}")

        try:
            diagnostics = json.loads(diagnostics_raw)
        except Exception:
            diagnostics = {"raw": diagnostics_raw}

        # Unique Bug ID
        timestamp = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        unique_token = uuid.uuid4().hex[:6]
        bug_id = f"BUG_{timestamp}_{unique_token}"

        # Save recording file
        recording_name = f"{bug_id}.webm"
        recording_file = RECORDINGS_DIR / recording_name

        video_file_info = files.get("video")
        if video_file_info:
            recording_file.write_bytes(video_file_info["data"])
        else:
            # Create a placeholder if no video provided
            recording_file.write_text("No video data received.", encoding="utf-8")

        # Save report JSON
        report_data = {
            "id": bug_id,
            "timestamp": datetime.datetime.utcnow().isoformat(),
            "title": title,
            "summary": summary,
            "priority": priority,
            "diagnostics": diagnostics,
            "recording_file": recording_name,
            "file_size_bytes": len(video_file_info["data"]) if video_file_info else 0,
        }

        report_json_file = REPORTS_DIR / f"{bug_id}.json"
        report_json_file.write_text(json.dumps(report_data, indent=2), encoding="utf-8")

        # Determine server host/origin
        host_header = self.headers.get("Host", f"localhost:{DEFAULT_PORT}")
        server_origin = f"http://{host_header}"

        # Create Notion ticket
        notion_url = None
        notion_err = None
        if NOTION_TOKEN:
            notion_url, notion_err = create_notion_ticket(
                title=title,
                summary=summary,
                priority=priority,
                diagnostics=diagnostics,
                recording_name=recording_name,
                server_origin=server_origin,
            )

        self.send_response(200)
        self._send_cors_headers()
        self.send_header("Content-Type", "application/json")
        self.end_headers()

        response = {
            "success": True,
            "bug_id": bug_id,
            "recording_name": recording_name,
            "recording_url": f"{server_origin}/recordings/{recording_name}",
            "notion_url": notion_url,
            "notion_error": notion_err,
            "local_saved": True,
            "message": (
                f"Ticket created in Notion: {notion_url}"
                if notion_url
                else (
                    f"Saved locally to bug-reports/. {notion_err or 'Set NOTION_TOKEN to create Notion tickets automatically.'}"
                )
            ),
        }

        self.wfile.write(json.dumps(response, indent=2).encode("utf-8"))


def run_server(port=DEFAULT_PORT, host="0.0.0.0"):
    server_address = (host, port)
    httpd = HTTPServer(server_address, BugReportHandler)
    print(f"🐞 SCOPE Bug Reporting Server running on http://{host}:{port}")
    print(f"📁 Recordings stored at: {RECORDINGS_DIR}")
    print(f"📁 Reports stored at:    {REPORTS_DIR}")
    if NOTION_TOKEN:
        print(f"🔗 Notion integration:  CONNECTED (Database ID: {NOTION_DATABASE_ID})")
    else:
        print("⚠️  Notion integration:  NOTION_TOKEN not set. Reports will be saved locally.")
        print("    Add NOTION_TOKEN=... to .env or environment to auto-sync to Notion.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
        httpd.server_close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="SCOPE Bug Reporting Server")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Port to listen on (default 8787)")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host interface (default 0.0.0.0)")
    args = parser.parse_args()

    run_server(port=args.port, host=args.host)
