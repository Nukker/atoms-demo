"""Auth flow tests: register, duplicate, login, JWT-protected /me."""


def test_register_and_me(client):
    resp = client.post("/api/auth/register", json={"email": "a@b.com", "password": "secret123"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["email"] == "a@b.com"
    token = data["token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "a@b.com"


def test_duplicate_email_conflict(client):
    client.post("/api/auth/register", json={"email": "dup@b.com", "password": "secret123"})
    resp = client.post("/api/auth/register", json={"email": "dup@b.com", "password": "secret123"})
    assert resp.status_code == 409


def test_login_success_and_failure(client):
    client.post("/api/auth/register", json={"email": "c@b.com", "password": "secret123"})

    ok = client.post("/api/auth/login", json={"email": "c@b.com", "password": "secret123"})
    assert ok.status_code == 200
    assert "token" in ok.json()

    bad = client.post("/api/auth/login", json={"email": "c@b.com", "password": "wrongpass"})
    assert bad.status_code == 401


def test_me_requires_token(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401
