import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")

from app.database import session as db_session
from app.database.session import Base
import app.models  # noqa: F401
from app.main import app


@pytest.fixture()
def client():
    engine = create_engine("sqlite:///./test.db", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[db_session.get_db] = override_get_db
    yield TestClient(app)
    Base.metadata.drop_all(engine)
    app.dependency_overrides.clear()


def test_register_and_login(client):
    r = client.post(
        "/api/auth/register",
        json={"email": "a@example.com", "password": "password123", "full_name": "A"},
    )
    assert r.status_code == 201
    assert r.json()["email"] == "a@example.com"

    r = client.post("/api/auth/login", json={"email": "a@example.com", "password": "password123"})
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_duplicate_registration_rejected(client):
    payload = {"email": "b@example.com", "password": "password123"}
    r1 = client.post("/api/auth/register", json=payload)
    assert r1.status_code == 201
    r2 = client.post("/api/auth/register", json=payload)
    assert r2.status_code == 400


def test_wrong_password_rejected(client):
    client.post(
        "/api/auth/register", json={"email": "c@example.com", "password": "password123"}
    )
    r = client.post("/api/auth/login", json={"email": "c@example.com", "password": "nope"})
    assert r.status_code == 401


def test_protected_route_requires_token(client):
    r = client.get("/api/users/me")
    assert r.status_code == 401


def test_protected_route_with_valid_token(client):
    client.post(
        "/api/auth/register", json={"email": "d@example.com", "password": "password123"}
    )
    login = client.post(
        "/api/auth/login", json={"email": "d@example.com", "password": "password123"}
    )
    token = login.json()["access_token"]
    r = client.get("/api/users/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "d@example.com"
