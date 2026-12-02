"""
Límites numéricos de los schemas (DEF-06).

Sin un máximo, valores como 3 000 000 000 pasaban la validación y PostgreSQL
los rechazaba por desbordar la columna INTEGER: la API respondía 500.
Se prueban los valores límite: el máximo pasa y el máximo + 1 se rechaza.
"""

import pytest
from pydantic import ValidationError

from app.schemas.actividad_aprendizaje import (
    DURACION_MAXIMA_MINUTOS,
    ActividadAprendizajeCreate,
    ActividadAprendizajeUpdate,
)
from app.schemas.ambiente import CAPACIDAD_MAXIMA, AmbienteCreate, AmbienteUpdate

SEDE = "11111111-1111-1111-1111-111111111111"
RESULTADO = "22222222-2222-2222-2222-222222222222"


def _ambiente(capacidad):
    return AmbienteCreate(sede_uuid=SEDE, nombre="101", capacidad=capacidad)


def _actividad(duracion):
    return ActividadAprendizajeCreate(
        resultado_uuid=RESULTADO,
        codigo="ACT-01",
        descripcion="Taller de prueba",
        tipo="TALLER",
        duracion_minutos=duracion,
    )


def test_los_maximos_son_los_acordados():
    assert CAPACIDAD_MAXIMA == 1000
    assert DURACION_MAXIMA_MINUTOS == 10_000


@pytest.mark.parametrize("capacidad", [1, 30, CAPACIDAD_MAXIMA])
def test_capacidad_valida(capacidad):
    assert _ambiente(capacidad).capacidad == capacidad


@pytest.mark.parametrize("capacidad", [0, -1, CAPACIDAD_MAXIMA + 1, 3_000_000_000])
def test_capacidad_fuera_de_rango(capacidad):
    with pytest.raises(ValidationError):
        _ambiente(capacidad)


def test_capacidad_es_opcional():
    assert _ambiente(None).capacidad is None


@pytest.mark.parametrize("capacidad", [CAPACIDAD_MAXIMA + 1, 3_000_000_000])
def test_capacidad_fuera_de_rango_al_actualizar(capacidad):
    with pytest.raises(ValidationError):
        AmbienteUpdate(capacidad=capacidad)


@pytest.mark.parametrize("duracion", [1, 120, DURACION_MAXIMA_MINUTOS])
def test_duracion_valida(duracion):
    assert _actividad(duracion).duracion_minutos == duracion


@pytest.mark.parametrize("duracion", [0, DURACION_MAXIMA_MINUTOS + 1, 3_000_000_000])
def test_duracion_fuera_de_rango(duracion):
    with pytest.raises(ValidationError):
        _actividad(duracion)


@pytest.mark.parametrize("duracion", [DURACION_MAXIMA_MINUTOS + 1, 3_000_000_000])
def test_duracion_fuera_de_rango_al_actualizar(duracion):
    with pytest.raises(ValidationError):
        ActividadAprendizajeUpdate(duracion_minutos=duracion)
