"""
Contrato de errores de la API (DEF-06).

Ningún dato de entrada debe provocar un 500, y todo error responde en JSON
con el formato de la API: {"success": false, "message": "..."}.
"""

import pytest
from sqlalchemy.exc import SQLAlchemyError

from app.repositories.ambiente_repository import AmbienteRepository

API = "/api/v1"


@pytest.fixture
def admin(client, admin_token):
    client.cookies.set("access_token", admin_token)
    return client


@pytest.fixture
def sede(admin):
    r = admin.post(f"{API}/sedes", json={"nombre": "Sede contrato", "direccion": "Calle 1 # 2-3"})
    assert r.status_code == 201, r.json()
    return r.json()["data"]


def _assert_error_json(response, status: int) -> dict:
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert body["success"] is False
    assert body["message"]
    return body


def test_capacidad_en_el_maximo_se_acepta(admin, sede):
    r = admin.post(f"{API}/ambientes", json={"sede_uuid": sede["uuid"], "nombre": "A1", "capacidad": 1000})
    assert r.status_code == 201, r.json()


@pytest.mark.parametrize("capacidad", [1001, 3_000_000_000])
def test_capacidad_fuera_de_rango_responde_422_y_no_500(admin, sede, capacidad):
    r = admin.post(f"{API}/ambientes", json={"sede_uuid": sede["uuid"], "nombre": "A1", "capacidad": capacidad})

    body = _assert_error_json(r, 422)
    assert "capacidad" in body["message"]
    assert body["errors"][0]["campo"] == "capacidad"


def test_capacidad_fuera_de_rango_al_actualizar_responde_422(admin, sede):
    creado = admin.post(f"{API}/ambientes", json={"sede_uuid": sede["uuid"], "nombre": "A1", "capacidad": 30})
    uuid = creado.json()["data"]["uuid"]

    r = admin.put(f"{API}/ambientes/{uuid}", json={"capacidad": 3_000_000_000})

    _assert_error_json(r, 422)


def test_json_mal_formado_responde_422_en_json(admin):
    r = admin.post(
        f"{API}/sedes",
        content='{"nombre": "Sede", ',
        headers={"Content-Type": "application/json"},
    )

    _assert_error_json(r, 422)


def test_error_de_base_de_datos_inesperado_responde_500_sin_detalles_internos(admin, monkeypatch):
    # Arrange: el repositorio falla como lo haría PostgreSQL ante un error no previsto
    def falla(*args, **kwargs):
        raise SQLAlchemyError("SELECT * FROM ambientes WHERE detalle_interno = 'secreto'")

    monkeypatch.setattr(AmbienteRepository, "get_all", falla)

    # Act
    r = admin.get(f"{API}/ambientes")

    # Assert: JSON con mensaje genérico; el SQL solo va al log del servidor
    body = _assert_error_json(r, 500)
    assert "SELECT" not in r.text
    assert "secreto" not in r.text
    assert body["message"] == "Ocurrió un error interno al procesar la solicitud."
