from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.database import get_db
from app.main import app
from app.models.base import Base
from app.models.roles import UserRole
from app.models.user import User

# La URL de la base de pruebas llega por la variable de entorno
# TEST_DATABASE_URL o por backend/.env. Nunca se escribe en el código.
TEST_DATABASE_URL = settings.test_database_url

SKIP_INTEGRATION_REASON = (
    "Pruebas de integración saltadas: define TEST_DATABASE_URL "
    "(en backend/.env o como variable de entorno) apuntando a una base *_test."
)

test_engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True) if TEST_DATABASE_URL else None

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autocommit=False,
    autoflush=False,
)


def pytest_collection_modifyitems(config, items):
    """Sin base de pruebas, salta las de integración; las unitarias corren igual."""

    if TEST_DATABASE_URL:
        return

    skip = pytest.mark.skip(reason=SKIP_INTEGRATION_REASON)

    for item in items:
        if "integration" in item.path.parts:
            item.add_marker(skip)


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

    if make_url(TEST_DATABASE_URL) == make_url(settings.database_url):
        raise RuntimeError(
            "TEST_DATABASE_URL y DATABASE_URL apuntan a la misma base. "
            "Usa una base aparte para las pruebas: se borra en cada ejecución."
        )

    with test_engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    if not TEST_DATABASE_URL:
        # Solo corren las pruebas unitarias: no se toca ninguna base de datos
        yield
        return

    # El esquema se crea con las migraciones, igual que en producción:
    # así existen el trigger fn_validar_horario y todos los constraints.
    _reset_schema()
    command.upgrade(_alembic_config(), "head")

    yield

    _reset_schema()


def _truncate_all_tables() -> None:
    """Vacía todas las tablas y reinicia sus secuencias.

    Se usa TRUNCATE y no un rollback porque los servicios hacen commit:
    un rollback al final de la prueba ya no deshace nada.
    """

    tables = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)

    with test_engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


@pytest.fixture
def db():
    # Cada prueba empieza con la base vacía: no depende de lo que dejaron
    # las anteriores ni de su orden de ejecución.
    _truncate_all_tables()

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

