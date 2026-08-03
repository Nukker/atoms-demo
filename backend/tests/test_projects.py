"""Project CRUD + ownership isolation tests."""


def _register(client, email):
    resp = client.post("/api/auth/register", json={"email": email, "password": "secret123"})
    return resp.json()["token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_create_list_get_project(client):
    token = _register(client, "owner@b.com")
    created = client.post("/api/projects", json={"title": "我的应用"}, headers=_auth(token))
    assert created.status_code == 201
    pid = created.json()["project"]["id"]

    listed = client.get("/api/projects", headers=_auth(token))
    assert listed.status_code == 200
    assert any(p["id"] == pid for p in listed.json())

    got = client.get(f"/api/projects/{pid}", headers=_auth(token))
    assert got.status_code == 200
    assert got.json()["project"]["title"] == "我的应用"
    assert got.json()["messages"] == []


def test_ownership_isolation_returns_404(client):
    owner = _register(client, "owner2@b.com")
    intruder = _register(client, "intruder@b.com")

    pid = client.post("/api/projects", json={}, headers=_auth(owner)).json()["project"]["id"]

    # Another user must not see it — 404 (not 403) to avoid leaking existence.
    resp = client.get(f"/api/projects/{pid}", headers=_auth(intruder))
    assert resp.status_code == 404

    resp = client.delete(f"/api/projects/{pid}", headers=_auth(intruder))
    assert resp.status_code == 404


def test_delete_project(client):
    token = _register(client, "del@b.com")
    pid = client.post("/api/projects", json={}, headers=_auth(token)).json()["project"]["id"]

    resp = client.delete(f"/api/projects/{pid}", headers=_auth(token))
    assert resp.status_code == 200

    resp = client.get(f"/api/projects/{pid}", headers=_auth(token))
    assert resp.status_code == 404


def test_generate_requires_ownership(client):
    owner = _register(client, "gen@b.com")
    intruder = _register(client, "gen2@b.com")
    pid = client.post("/api/projects", json={}, headers=_auth(owner)).json()["project"]["id"]

    resp = client.post(
        "/api/generate",
        json={"project_id": pid, "prompt": "做个东西"},
        headers=_auth(intruder),
    )
    assert resp.status_code == 404
