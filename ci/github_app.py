"""Mint a repository-scoped GitHub App token without exposing the private key."""
import base64
import json
from pathlib import Path
import subprocess
import time
from urllib.request import Request, urlopen


API = "https://api.github.com"


def encoded(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=")


def app_jwt(app_id, key):
    now = int(time.time())
    header = encoded(b'{"alg":"RS256","typ":"JWT"}')
    payload = encoded(json.dumps({"iat": now - 60, "exp": now + 540, "iss": app_id}).encode())
    message = header + b"." + payload
    signature = subprocess.run(["openssl", "dgst", "-sha256", "-sign", str(key)], input=message,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, timeout=30).stdout
    return (message + b"." + encoded(signature)).decode("ascii")


def request(path, jwt, payload=None):
    headers = {"Authorization": f"Bearer {jwt}", "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json"}
    body = json.dumps(payload).encode() if payload is not None else None
    with urlopen(Request(API + path, data=body, headers=headers), timeout=30) as reply:
        return json.load(reply)


def installation_token(repository, app_id, key, trusted_root):
    key = Path(key).resolve()
    if key == trusted_root or trusted_root in key.parents or not key.is_file():
        raise ValueError("App private key must be a regular file outside the trusted checkout")
    if not isinstance(app_id, int) or app_id <= 0:
        raise ValueError("App ID must be a positive number")
    jwt = app_jwt(app_id, key)
    installation = request(f"/repos/{repository}/installation", jwt)
    identifier = installation.get("id")
    if not isinstance(identifier, int) or identifier <= 0:
        raise ValueError("GitHub App installation was not found")
    response = request(f"/app/installations/{identifier}/access_tokens", jwt,
                       {"repositories": [repository.split("/", 1)[1]],
                        "permissions": {"statuses": "write", "pull_requests": "read"}})
    token = response.get("token")
    permissions = response.get("permissions", {})
    if not isinstance(token, str) or not token or permissions.get("statuses") != "write" or permissions.get("pull_requests") != "read":
        raise ValueError("GitHub App did not grant the required scoped permissions")
    return token
