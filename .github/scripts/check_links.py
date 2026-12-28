# Daily link expiry scan. Ye script GitHub Actions me chalti hai.
# Muse links nahi padhta/dekhta; script sirf status code check karke
# link-status.json me movie id + quality + ok/expired likhti hai.
import json, urllib.request, urllib.error, pathlib, datetime

def check(url):
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, method=method,
                headers={"User-Agent": "Mozilla/5.0", "Range": "bytes=0-0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.status < 400
        except urllib.error.HTTPError as e:
            if e.code in (404, 410, 403, 401):
                return False
            continue
        except Exception:
            continue
    return False

items = json.loads(pathlib.Path("list.json").read_text())
status = {"checkedAt": datetime.datetime.utcnow().isoformat() + "Z", "movies": {}}
for m in items if isinstance(items, list) else []:
    entry = {}
    for field in ("playQualities", "downloadQualities"):
        for q, url in (m.get(field) or {}).items():
            if url:
                entry[q] = "ok" if check(url) else "expired"
    status["movies"][str(m.get("id"))] = entry
pathlib.Path("link-status.json").write_text(json.dumps(status, indent=2))
print("scan complete:", len(status["movies"]), "movies")
