"""Starts the API on a free port, runs the cases, writes real results to evidence/."""
import csv, json, threading, urllib.error, urllib.request
from pathlib import Path
import app

ROOT = Path(__file__).parent
app.load(ROOT / "data" / "practice-data.csv")
loaded, rejected = len(app.ITEMS), list(app.REJECTED)
app.Handler.log_message = lambda *a: None
server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def call(method, path, body=None, ctype="application/json"):
    data = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{server.server_port}{path}", data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", ctype)
    try:
        with opener.open(req, timeout=5) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)

new = {"sku": "SKU-009", "name": "Sample D", "quantity": 2, "reorder_level": 5, "role": "agent"}
# id, case, method, path, body, expected status, extra check, content type
CASES = [
    ("T01", "Normal input", "POST", "/items", new, 201, lambda b: b["low_stock"] is True),
    ("T02", "Missing or empty input", "POST", "/items", {}, 422, lambda b: len(b["details"]) == 5),
    ("T03", "Constraint violation", "PATCH", "/items/SKU-001", {"quantity": -1}, 422, None),
    ("T04", "List all items", "GET", "/items", None, 200, lambda b: b["count"] == 9),
    ("T05", "Low stock filter", "GET", "/items?low_stock=true", None, 200, lambda b: all(i["low_stock"] for i in b["items"])),
    ("T06", "Get one item", "GET", "/items/SKU-001", None, 200, lambda b: b["quantity"] == 9),
    ("T07", "Unknown SKU", "GET", "/items/SKU-999", None, 404, None),
    ("T08", "Duplicate SKU", "POST", "/items", new, 409, None),
    ("T09", "Valid partial update", "PATCH", "/items/SKU-001", {"quantity": 20}, 200, lambda b: b["quantity"] == 20 and b["name"] == "Sample B"),
    ("T10", "Malformed JSON", "POST", "/items", b"{bad", 400, None),
    ("T11", "Wrong content type", "POST", "/items", b"x", 415, None, "text/plain"),
    ("T12", "Method not allowed", "DELETE", "/items/SKU-001", None, 405, None),
    ("T13", "Oversized body", "POST", "/items", b"x" * 10001, 413, None),
]

results, log = [], [f"CSV import: {loaded} loaded, {len(rejected)} rejected (synthetic data)"]
for tid, name, method, path, body, status, extra, *ctype in CASES:
    try:
        got, reply = call(method, path, body, *ctype)
        ok = got == status and (extra is None or extra(reply))
        observed, shown = str(got), json.dumps(reply)
    except Exception as exc:
        ok, observed, shown = False, "request failed", repr(exc)
    expected = f"HTTP {status}" + (" and body check" if extra else "")
    results.append([tid, name, expected, f"HTTP {observed}", "PASS" if ok else "FAIL", f"evidence/test-log.txt [{tid}]"])
    sent = repr(body[:40]) if isinstance(body, bytes) else json.dumps(body)
    log.append(f"\n[{tid}] {name}: {'PASS' if ok else 'FAIL'}\n> {method} {path} {sent}\n< {observed} {shown}")
server.shutdown()

out = ROOT / "evidence"
out.mkdir(exist_ok=True)
with open(out / "validation-results.csv", "w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows([["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"], *results])
(out / "test-log.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
(out / "import-report.json").write_text(json.dumps({"loaded": loaded, "rejected": rejected}, indent=2), encoding="utf-8")
passed = sum(r[4] == "PASS" for r in results)
print(f"{passed}/{len(results)} passed. See the evidence/ folder.")
raise SystemExit(passed != len(results))
