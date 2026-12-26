#!/usr/bin/env python3
"""Publish hote hi FCM topic notification bhejo (automated system).

Ye script DATA repo (trendm-play-data) me chalegi, jahan list.json hai.
Secret: FCM_SERVICE_ACCOUNT_JSON (Rinku khud GitHub Secrets me dalega).
Muse admin content nahi padhta — ye automated system hai, sirf sabse
nayi entry ka sirf title/poster/id notification me jata hai, link kabhi nahi.
"""
import base64, json, os, subprocess, sys, time, urllib.request, urllib.parse

def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

def access_token(sa: dict) -> str:
    now = int(time.time())
    header = b64url(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    claims = b64url(json.dumps({
        "iss": sa["client_email"],
        "scope": "https://www.googleapis.com/auth/firebase.messaging",
        "aud": "https://oauth2.googleapis.com/token",
        "iat": now, "exp": now + 3600,
    }).encode())
    signing_input = f"{header}.{claims}".encode()
    # openssl ko key file chahiye; temp file use karo
    with open("/tmp/fcm_key.pem", "w") as f:
        f.write(sa["private_key"])
    proc = subprocess.run(
        ["openssl", "dgst", "-sha256", "-sign", "/tmp/fcm_key.pem"],
        input=signing_input, capture_output=True, check=True)
    jwt = f"{header}.{claims}.{b64url(proc.stdout)}"
    data = urllib.parse.urlencode({
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": jwt,
    }).encode()
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=data)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["access_token"]

def main() -> int:
    secret = os.environ.get("FCM_SERVICE_ACCOUNT_JSON", "").strip()
    if not secret:
        print("FCM_SERVICE_ACCOUNT_JSON secret nahi dala gaya — notification skip. "
              "Rinku ko GitHub Secrets me ye secret dalna hoga.")
        return 0
    items = json.load(open("list.json"))
    if isinstance(items, dict):
        items = items.get("videos", [])
    if not items:
        print("list khali hai — notification nahi")
        return 0
    v = max(items, key=lambda x: x.get("publishedAt", 0))
    # Duplicate rok: list edit/order badalne par bhi workflow chalta hai.
    # Sirf tab bhejo jab sabse nayi entry pichhle version se nayi ho.
    try:
        prev_raw = subprocess.run(["git", "show", "HEAD~1:list.json"],
                                  capture_output=True, text=True, timeout=15)
        if prev_raw.returncode == 0:
            prev = json.loads(prev_raw.stdout)
            if isinstance(prev, dict):
                prev = prev.get("videos", [])
            prev_newest = max((x.get("publishedAt", 0) for x in prev), default=0)
            if v.get("publishedAt", 0) <= prev_newest:
                print("Koi nayi movie nahi (sirf edit/order) — notification skip")
                return 0
    except Exception:
        pass
    poster = v.get("poster", "") or ""
    if poster and not poster.startswith("http"):
        poster = ("https://raw.githubusercontent.com/TrendMPlay/"
                  "trendm-play-data/main/" + poster.lstrip("/"))
    sa = json.loads(secret)
    token = access_token(sa)
    project = sa.get("project_id", "trendm-play")
    payload = {
        "message": {
            "topic": "new_videos",
            "notification": {
                "title": v.get("title", "New video available!"),
                "body": "Watch the new video on TrendM Play",
                "image": poster,
            },
            "data": {
                "title": v.get("title", ""),
                "body": "Watch the new video on TrendM Play",
                "poster": poster,
                "id": str(v.get("id", "")),
                "type": "new_video",
            },
            "android": {"priority": "high",
                        "notification": {"channel_id": "new_videos"}},
        }
    }
    req = urllib.request.Request(
        f"https://fcm.googleapis.com/v1/projects/{project}/messages:send",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token}",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        print("Notification bhej di gayi, status", r.status)
    return 0

if __name__ == "__main__":
    sys.exit(main())
