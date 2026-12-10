import jwt
import pytest

from app import auth
from app.config import settings

PASSWORD = "una-contraseña-larga"


def _login(client, email, password=PASSWORD):
    return client.post("/auth/login", json={"email": email, "password": password})


@pytest.fixture()
def users(auth_client):
    """Un administrador y un usuario normal creados en la base de datos de pruebas."""
    from app import main

    db = next(main.app.dependency_overrides[main.get_db]())
    auth.create_user(db, "Admin@Example.com", "Admin", PASSWORD, "admin")
    auth.create_user(db, "ana@example.com", "Ana", PASSWORD, "user")
    db.close()
    return auth_client


def _headers(client, email):
    token = _login(client, email).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_everything_requires_login_except_health_and_login(auth_client):
    assert auth_client.get("/health").status_code == 200
    for method, path in [
        ("get", "/opportunities"),
        ("post", "/opportunities"),
        ("get", "/documents/1"),
        ("get", "/knowledge/documents"),
        ("get", "/knowledge/search?q=a"),
        ("get", "/documents/1/export.xlsx"),
        ("get", "/documents/1/assessments"),
        ("get", "/users"),
        ("get", "/auth/me"),
    ]:
        assert getattr(auth_client, method)(path).status_code == 401, path


def test_login_and_me(users):
    r = _login(users, "admin@example.com")  # el correo no distingue mayúsculas
    assert r.status_code == 200 and r.json()["user"]["role"] == "admin"
    assert "password" not in r.text
    me = users.get("/auth/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"})
    assert me.json()["email"] == "admin@example.com"


def test_wrong_credentials_give_the_same_error(users):
    a = _login(users, "admin@example.com", "otra-contraseña-larga")
    b = _login(users, "nadie@example.com")
    assert a.status_code == b.status_code == 401 and a.json() == b.json()


def test_lockout_after_repeated_failures(users):
    for _ in range(auth.MAX_FAILURES):
        assert _login(users, "ana@example.com", "mala-contraseña-1").status_code == 401
    assert _login(users, "ana@example.com").status_code == 429  # ni con la buena


def test_invalid_expired_and_forged_tokens(users):
    h = _headers(users, "ana@example.com")
    assert users.get("/opportunities", headers=h).status_code == 200
    assert users.get("/opportunities", headers={"Authorization": "Bearer basura"}).status_code == 401
    forged = jwt.encode({"sub": "1"}, "otro-secreto-distinto-de-treinta-y-dos-bytes", algorithm="HS256")
    assert users.get("/opportunities", headers={"Authorization": f"Bearer {forged}"}).status_code == 401
    expired = jwt.encode({"sub": "1", "exp": 1}, auth.jwt_secret(), algorithm="HS256")
    assert users.get("/opportunities", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
    none_alg = jwt.encode({"sub": "1"}, None, algorithm="none")
    assert users.get("/opportunities", headers={"Authorization": f"Bearer {none_alg}"}).status_code == 401


def test_roles(users):
    admin, ana = _headers(users, "admin@example.com"), _headers(users, "ana@example.com")
    assert users.get("/users", headers=ana).status_code == 403
    assert users.post("/users", headers=ana, json={"email": "x@example.com", "name": "X", "password": PASSWORD}).status_code == 403
    assert users.get("/users", headers=admin).status_code == 200
    # El usuario normal sí trabaja con oportunidades
    assert users.post("/opportunities", headers=ana, json={"name": "P"}).status_code == 201
    # Borrar conocimiento es solo de administradores
    files = {"file": ("a.md", "Texto de la empresa para la base".encode(), "text/markdown")}
    kid = users.post("/knowledge/documents", headers=ana, files=files, data={"category": "otro"}).json()["id"]
    assert users.delete(f"/knowledge/documents/{kid}", headers=ana).status_code == 403
    assert users.delete(f"/knowledge/documents/{kid}", headers=admin).status_code == 204


def test_admin_manages_users(users):
    admin = _headers(users, "admin@example.com")
    r = users.post("/users", headers=admin, json={"email": "Luis@Example.com", "name": "Luis", "password": PASSWORD})
    assert r.status_code == 201 and r.json()["role"] == "user" and r.json()["email"] == "luis@example.com"
    assert users.post("/users", headers=admin, json={"email": "luis@example.com", "name": "L", "password": PASSWORD}).status_code == 409
    assert users.post("/users", headers=admin, json={"email": "corto@example.com", "name": "C", "password": "123"}).status_code == 422
    assert users.post("/users", headers=admin, json={"email": "sin-arroba", "name": "C", "password": PASSWORD}).status_code == 422
    assert _login(users, "luis@example.com").status_code == 200


def test_deactivating_a_user_cuts_their_session_immediately(users):
    admin, ana = _headers(users, "admin@example.com"), _headers(users, "ana@example.com")
    ana_id = users.get("/auth/me", headers=ana).json()["id"]
    assert users.patch(f"/users/{ana_id}", headers=admin, json={"active": False}).status_code == 200
    assert users.get("/opportunities", headers=ana).status_code == 401
    assert _login(users, "ana@example.com").status_code == 401


def test_password_change_and_last_admin_protection(users):
    admin = _headers(users, "admin@example.com")
    admin_id = users.get("/auth/me", headers=admin).json()["id"]
    assert users.patch(f"/users/{admin_id}", headers=admin, json={"active": False}).status_code == 409
    assert users.patch(f"/users/{admin_id}", headers=admin, json={"role": "user"}).status_code == 409
    assert users.patch(f"/users/{admin_id}", headers=admin, json={"password": "corta"}).status_code == 422
    assert users.patch(f"/users/{admin_id}", headers=admin, json={"password": "nueva-contraseña-larga"}).status_code == 200
    assert _login(users, "admin@example.com").status_code == 401
    assert _login(users, "admin@example.com", "nueva-contraseña-larga").status_code == 200


def test_bootstrap_admin_only_when_there_are_no_users(auth_client, monkeypatch):
    from app import main

    db = next(main.app.dependency_overrides[main.get_db]())
    monkeypatch.setattr(settings, "admin_email", "root@example.com")
    monkeypatch.setattr(settings, "admin_password", PASSWORD)
    auth.bootstrap_admin(db)
    auth.bootstrap_admin(db)  # la segunda vez no hace nada
    assert [u["email"] for u in _list(auth_client)] == ["root@example.com"]
    db.close()


def _list(client):
    return client.get("/users", headers=_headers(client, "root@example.com")).json()
