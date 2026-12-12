"""Security, authentication, encryption vault, and path traversal tests."""

from pathlib import Path

import pytest
from fastapi import HTTPException

from app.core.security import decrypt_secret, encrypt_secret, mask_secret, safe_join


def test_api_authentication_required(client):
    r_unauth = client.get("/api/projects")
    assert r_unauth.status_code == 401

    r_bad = client.get("/api/projects", headers={"X-API-Token": "wrong-token"})
    assert r_bad.status_code == 401

    r_ok = client.get("/api/projects", headers={"X-API-Token": "test-ladorani-token"})
    assert r_ok.status_code == 200


def test_secret_encryption_roundtrip():
    secret = "sk-test-secret-1234567890"
    enc = encrypt_secret(secret)
    assert enc != secret
    assert decrypt_secret(enc) == secret
    assert mask_secret(secret) == "sk-t...7890"


def test_path_traversal_blocked(tmp_path: Path):
    with pytest.raises(HTTPException) as exc:
        safe_join(tmp_path, "../../etc/passwd")
    assert exc.value.status_code == 400


def test_invalid_media_extension_rejected(client, auth_headers):
    proj = client.post("/api/projects", json={"name": "Invalid Upload Test"}, headers=auth_headers).json()
    res = client.post(
        f"/api/projects/{proj['id']}/media",
        headers=auth_headers,
        files={"file": ("malware.exe", b"not-a-video", "application/octet-stream")},
    )
    assert res.status_code == 400
