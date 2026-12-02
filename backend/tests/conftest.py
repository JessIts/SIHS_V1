import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.database import get_db
from app.main import app
from app.models.roles import UserRole
from app.models.user import User

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres:admin@localhost:5433/sihs_test",
)

test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True,
)

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autocommit=False,
    autoflush=False,
)


BACKEND_DIR = Path(__file__).resolve().parents[1]


def _alembic_config() -> Config:
    """Configuración de Alembic apuntando a la base de pruebas."""

    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    config.attributes["database_url"] = TEST_DATABASE_URL
    return config


def _reset_schema() -> None:
    """Borra todo el esquema de la base de pruebas.

    Por seguridad, solo actúa sobre bases cuyo nombre termina en "_test":
    así una variable mal configurada nunca borra la base de desarrollo.
    """

    database = make_url(TEST_DATABASE_URL).database or ""

    if not database.endswith("_test"):
        raise RuntimeError(
            f"TEST_DATABASE_URL apunta a '{database}'. "
            "Las pruebas solo se ejecutan contra una base cuyo nombre termine en '_test'."
        )

    with test_engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    # El esquema se crea con las migraciones, igual que en producción:
    # así existen el trigger fn_validar_horario y todos los constraints.
    _reset_schema()
    command.upgrade(_alembic_config(), "head")

    yield

    _reset_schema()


@pytest.fixture
def db():
    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def user(client):
    email = f"user-{uuid4()}@example.com"

    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Usuario Test",
            "email": email,
            "phone": "3001234567",
            "document_number": f"U-{str(uuid4())[:8]}",
            "password": "Password123!",
        },
    )

    assert response.status_code == 201, response.json()

    return response.json()["data"]


@pytest.fixture
def user_token(client, user):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": user["email"],
            "password": "Password123!",
        },
    )

    assert response.status_code == 200

    token = response.cookies["access_token"]

    # Cada prueba envía su cookie explícitamente: se limpia la del cliente
    client.cookies.clear()

    return token


@pytest.fixture
def admin_user(client, db):
    email = f"admin-{uuid4()}@example.com"

    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Administrador Test",
            "email": email,
            "phone": "3001234567",
            "document_number": f"A-{str(uuid4())[:8]}",
            "password": "Password123!",
        },
    )

    assert response.status_code == 201, response.json()

    user_uuid = response.json()["data"]["uuid"]

    admin = (
        db.query(User)
        .filter(User.uuid == user_uuid)
        .first()
    )

    assert admin is not None

    admin.role = UserRole.ADMIN
    db.commit()
    db.refresh(admin)

    return admin


@pytest.fixture
def admin_token(client, admin_user):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": admin_user.email,
            "password": "Password123!",
        },
    )

    assert response.status_code == 200

    token = response.cookies["access_token"]

    client.cookies.clear()

    return token

