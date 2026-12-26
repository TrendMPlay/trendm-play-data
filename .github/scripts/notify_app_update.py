#!/usr/bin/env python3
"""Naya version release hote hi FCM update notification bhejo.

Ye script DATA repo (trendm-play-data) me chalegi, jahan list.json hai.
Secret: FCM_SERVICE_ACCOUNT_JSON (Rinku khud GitHub Secrets me dalega).
Muse admin content nahi padhta — ye automated system hai, sirf sabse
nayi entry ka title/poster notification me jata hai.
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
        print("FCM_SERVICE_ACCOUNT_JSON secret nahi dala gaya — push notification skip. "
              "App khulte hi local update popup/notification phir bhi aayega.")
        return 0
    tag = os.environ.get("RELEASE_TAG", "").strip() or "new version"
    sa = json.loads(secret)
    token = access_token(sa)
    project = sa.get("project_id", "trendm-play")
    payload = {
        "message": {
            "topic": "app_updates",
            "notification": {
                "title": "New Update Released",
                "body": f"TrendM Play {tag} is ready. Tap to update.",
            },
            "data": {
                "type": "app_update",
                "title": "New Update Released",
                "body": f"TrendM Play {tag} is ready. Tap to update.",
                "version": tag,
            },
            "android": {"priority": "high",
                        "notification": {"channel_id": "app_updates"}},
        }
    }
    req = urllib.request.Request(
        f"https://fcm.googleapis.com/v1/projects/{project}/messages:send",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token}",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        print("Update notification bhej di gayi, status", r.status)
    return 0

if __name__ == "__main__":
    sys.exit(main())
