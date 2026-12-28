"""Inventory API (practice project, synthetic data). Standard library only."""
import csv, json, re, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

FIELDS = ("sku", "name", "quantity", "reorder_level", "role")
ROLES = ("owner", "requester", "agent")
MAX_INT, MAX_BODY = 1_000_000_000, 10_000
ITEMS, REJECTED, LOCK = {}, [], threading.Lock()

def check(data, partial=False):
    """Return a list of validation errors (empty list means valid)."""
    allowed = FIELDS[1:] if partial else FIELDS
    errors = [f"{k}: not allowed" for k in data if k not in allowed]
    if partial and not data:
        errors.append("body: at least one field is required")
    if not partial:
        errors += [f"{k}: required" for k in FIELDS if k not in data]
    for k, v in data.items():
        if k not in allowed:
            continue
        if k == "sku" and not (isinstance(v, str) and re.fullmatch(r"SKU-[0-9]{3}", v)):
            errors.append("sku: must look like SKU-001")
        elif k == "name" and not (isinstance(v, str) and 0 < len(v.strip()) <= 100):
            errors.append("name: 1-100 characters, not blank")
        elif k in ("quantity", "reorder_level") and not (type(v) is int and 0 <= v <= MAX_INT):
            errors.append(f"{k}: integer from 0 to {MAX_INT}")
        elif k == "role" and v not in ROLES:
            errors.append("role: one of " + ", ".join(ROLES))
    return errors

def view(item):
    return {**item, "low_stock": item["quantity"] <= item["reorder_level"]}

def load(path):
    """First row per SKU wins; later duplicates and bad rows are recorded."""
    ITEMS.clear()
    REJECTED.clear()
    with open(path, newline="", encoding="utf-8-sig") as f:
        for line, row in enumerate(csv.DictReader(f), start=2):
            try:
                row["quantity"] = int(row["quantity"])
                row["reorder_level"] = int(row["reorder_level"])
                errors = check(row)
            except (KeyError, TypeError, ValueError):
                errors = ["row: missing column or non-integer number"]
            if not errors and row["sku"] in ITEMS:
                errors = ["sku: duplicate"]
            if errors:
                REJECTED.append({"line": line, "sku": row.get("sku"), "errors": errors})
            else:
                ITEMS[row["sku"]] = row

class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def send(self, status, body, headers=None):
        raw = json.dumps(body, indent=2).encode()
        self.send_response(status)
        for k, v in {"Content-Type": "application/json", "Content-Length": str(len(raw)), **(headers or {})}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def error(self, status, message, details=None, headers=None):
        self.send(status, {"error": message, "details": details or []}, headers)

    def handle_request(self):
        url = urlsplit(self.path)
        length = self.headers.get("Content-Length", "0")
        if not re.fullmatch(r"[0-9]{1,9}", length):
            return self.error(400, "invalid Content-Length")
        if int(length) > MAX_BODY:
            return self.error(413, "body too large")
        body = self.rfile.read(int(length))

        match = re.fullmatch(r"/items(?:/([^/]+))?", url.path)
        if not match:
            return self.error(404, "route not found")
        sku = match.group(1)
        allowed = ("GET", "PATCH") if sku else ("GET", "POST")
        if self.command not in allowed:
            return self.error(405, "method not allowed", headers={"Allow": ", ".join(allowed)})

        if self.command == "GET":
            if sku:
                with LOCK:
                    item = ITEMS.get(sku)
                    return self.send(200, view(item)) if item else self.error(404, "item not found")
            query = parse_qs(url.query, keep_blank_values=True)
            low = query.get("low_stock", [None])[0]
            if set(query) - {"low_stock"} or low not in (None, "true", "false"):
                return self.error(400, "only low_stock=true|false is supported")
            with LOCK:
                items = [view(i) for _, i in sorted(ITEMS.items())]
            if low:
                items = [i for i in items if i["low_stock"] == (low == "true")]
            return self.send(200, {"count": len(items), "items": items})

        if self.headers.get_content_type() != "application/json":
            return self.error(415, "Content-Type must be application/json")
        try:
            data = json.loads(body)
        except (ValueError, RecursionError):
            return self.error(400, "malformed or empty JSON")
        if not isinstance(data, dict):
            return self.error(400, "body must be a JSON object")

        with LOCK:
            if sku and sku not in ITEMS:
                return self.error(404, "item not found")
            errors = check(data, partial=bool(sku))
            if errors:
                return self.error(422, "validation failed", errors)
            if sku:
                ITEMS[sku].update(data)
                return self.send(200, view(ITEMS[sku]))
            if data["sku"] in ITEMS:
                return self.error(409, "sku already exists")
            ITEMS[data["sku"]] = data
            return self.send(201, view(data), {"Location": f"/items/{data['sku']}"})

    do_GET = do_POST = do_PATCH = do_PUT = do_DELETE = handle_request

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    load(Path(__file__).parent / "data" / "practice-data.csv")
    print(f"Loaded {len(ITEMS)} items, rejected {len(REJECTED)} rows")
    print(f"Serving on http://127.0.0.1:{port}/items  (Ctrl+C to stop)")
    try:
        ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
    except KeyboardInterrupt:
        pass