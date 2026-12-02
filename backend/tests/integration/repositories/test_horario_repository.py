"""
Repositorio de horarios contra PostgreSQL real (semana 6 del bootcamp).

Los datos se crean directamente con los modelos, sin pasar por la API ni por
los servicios: aquí se prueba solo la capa de datos. Cada restricción de la
tabla `horarios` queda documentada con su propio test.

La base se vacía antes de cada prueba (fixture `db` en conftest.py), así que
cada test crea exactamente lo que necesita.
"""

from datetime import date, time
from uuid import uuid4

import pytest
from sqlalchemy.exc import DataError, IntegrityError

from app.models.ambiente import Ambiente
from app.models.competencia import Competencia
from app.models.coordinacion import Coordinacion
from app.models.dia_semana import DiaSemana
from app.models.enums import EstadoFicha, EstadoTrimestre, ModalidadClase, ModalidadFicha
from app.models.ficha import Ficha
from app.models.ficha_trimestre import FichaTrimestre
from app.models.franja_horaria import FranjaHoraria
from app.models.horario import Horario
from app.models.jornada import Jornada
from app.models.programa import Programa
from app.models.resultado_aprendizaje import ResultadoAprendizaje
from app.models.roles import UserRole
from app.models.sede import Sede
from app.models.trimestre import Trimestre
from app.models.user import User
from app.repositories.horario_repository import HorarioRepository

# ----------------------------------------------------------------------
# Datos de prueba


def _instructor(db, nombre: str) -> User:
    sufijo = uuid4().hex[:8]
    user = User(
        name=nombre,
        email=f"{sufijo}@example.com",
        phone="3001234567",
        document_number=f"D-{sufijo}",
        password_hash="hash-de-prueba",
        role=UserRole.INSTRUCTOR,
    )
    db.add(user)
    return user


def _ficha_trimestre(db, programa, jornada, trimestre, codigo: str) -> FichaTrimestre:
    ficha = Ficha(
        codigo=codigo,
        programa=programa,
        jornada=jornada,
        modalidad=ModalidadFicha.PRESENCIAL,
        fecha_inicio=date(2024, 10, 1),
        fecha_fin=date(2026, 12, 31),
        estado=EstadoFicha.EN_FORMACION,
    )
    ft = FichaTrimestre(ficha=ficha, trimestre=trimestre, trimestre_ficha=7, horas_semanales=24)
    db.add_all([ficha, ft])
    return ft


@pytest.fixture
def datos(db):
    """Un centro mínimo: 2 días, 2 franjas, 2 ambientes, 2 instructores y 2 fichas en el trimestre."""

    jornada = Jornada(nombre="TARDE")
    franja_1 = FranjaHoraria(jornada=jornada, hora_inicio=time(12, 0), hora_fin=time(15, 0), orden=1)
    franja_2 = FranjaHoraria(jornada=jornada, hora_inicio=time(15, 0), hora_fin=time(18, 0), orden=2)
    lunes = DiaSemana(numero=1, nombre="LUNES")
    martes = DiaSemana(numero=2, nombre="MARTES")

    coordinacion = Coordinacion(nombre="Coordinación de prueba")
    sede = Sede(nombre="Sede de prueba", direccion="Calle 1 # 2-3", tipo="PRINCIPAL")
    ambiente_a = Ambiente(sede=sede, nombre="101", capacidad=30, coordinacion=coordinacion)
    ambiente_b = Ambiente(sede=sede, nombre="102", capacidad=30, coordinacion=coordinacion)

    programa = Programa(codigo="P-01", nombre="PROGRAMA DE PRUEBA", coordinacion=coordinacion)
    competencia = Competencia(programa=programa, codigo="C1", descripcion="Competencia de prueba")
    resultado = ResultadoAprendizaje(competencia=competencia, codigo="15", descripcion="Resultado de prueba")

    trimestre = Trimestre(
        anio=2026,
        numero=3,
        fecha_inicio=date(2026, 7, 9),
        fecha_fin=date(2026, 9, 28),
        estado=EstadoTrimestre.ACTIVO,
    )

    db.add_all([
        jornada, franja_1, franja_2, lunes, martes, coordinacion, sede,
        ambiente_a, ambiente_b, programa, competencia, resultado, trimestre,
    ])

    datos = {
        "franja_1": franja_1,
        "franja_2": franja_2,
        "lunes": lunes,
        "martes": martes,
        "ambiente_a": ambiente_a,
        "ambiente_b": ambiente_b,
        "resultado": resultado,
        "trimestre": trimestre,
        "instructor_1": _instructor(db, "INSTRUCTOR UNO"),
        "instructor_2": _instructor(db, "INSTRUCTOR DOS"),
        "ft_1": _ficha_trimestre(db, programa, jornada, trimestre, "F1"),
        "ft_2": _ficha_trimestre(db, programa, jornada, trimestre, "F2"),
    }

    db.flush()
    return datos


def _casilla(d: dict, **cambios) -> Horario:
    """Una casilla válida: ficha 1, lunes, franja 1, instructor 1, ambiente A."""

    valores = {
        "ficha_trimestre": d["ft_1"],
        "trimestre_id": d["trimestre"].id,
        "dia": d["lunes"],
        "franja": d["franja_1"],
        "resultado": d["resultado"],
        "instructor": d["instructor_1"],
        "modalidad": ModalidadClase.PRESENCIAL,
        "ambiente": d["ambiente_a"],
    }
    valores.update(cambios)
    return Horario(**valores)


# ----------------------------------------------------------------------
# Métodos del repositorio


def test_create_y_get_by_uuid(db, datos):
    repo = HorarioRepository(db)

    creada = repo.create(_casilla(datos))
    db.flush()

    encontrada = repo.get_by_uuid(creada.uuid)
    assert encontrada is not None
    assert encontrada.id == creada.id
    assert encontrada.ambiente.nombre == "101"


def test_get_all_pagina_y_ordena_por_id(db, datos):
    repo = HorarioRepository(db)
    creadas = [
        repo.create(_casilla(datos, dia=datos["lunes"], franja=datos["franja_1"])),
        repo.create(_casilla(datos, dia=datos["lunes"], franja=datos["franja_2"])),
        repo.create(_casilla(datos, dia=datos["martes"], franja=datos["franja_1"])),
    ]
    db.flush()

    pagina_1, total = repo.get_all(page=1, limit=2)
    pagina_2, _ = repo.get_all(page=2, limit=2)

    assert total == 3
    assert [h.id for h in pagina_1] == [creadas[0].id, creadas[1].id]
    assert [h.id for h in pagina_2] == [creadas[2].id]


def test_find_conflict_encuentra_choque_y_respeta_exclude_id(db, datos):
    repo = HorarioRepository(db)
    existente = repo.create(_casilla(datos))
    db.flush()

    misma_celda = (
        Horario.ficha_trimestre_id == datos["ft_1"].id,
        Horario.dia_id == datos["lunes"].id,
        Horario.franja_id == datos["franja_1"].id,
    )

    assert repo.find_conflict(*misma_celda).id == existente.id
    # Al editar una casilla, ella misma no cuenta como choque
    assert repo.find_conflict(*misma_celda, exclude_id=existente.id) is None


def test_get_by_ficha_trimestre_ordena_por_franja_y_luego_por_dia(db, datos):
    repo = HorarioRepository(db)

    # Se insertan desordenadas a propósito
    martes_f2 = repo.create(_casilla(datos, dia=datos["martes"], franja=datos["franja_2"]))
    lunes_f2 = repo.create(_casilla(datos, dia=datos["lunes"], franja=datos["franja_2"]))
    martes_f1 = repo.create(_casilla(datos, dia=datos["martes"], franja=datos["franja_1"]))
    lunes_f1 = repo.create(_casilla(datos, dia=datos["lunes"], franja=datos["franja_1"]))
    # Una casilla de otra ficha no debe aparecer
    repo.create(_casilla(datos, ficha_trimestre=datos["ft_2"], instructor=datos["instructor_2"],
                         ambiente=datos["ambiente_b"]))
    db.flush()

    resultado = repo.get_by_ficha_trimestre(datos["ft_1"].id)

    assert [h.id for h in resultado] == [lunes_f1.id, martes_f1.id, lunes_f2.id, martes_f2.id]


# ----------------------------------------------------------------------
# Restricciones de la tabla `horarios`


def _assert_rechazada(db, casilla: Horario, restriccion: str, error=IntegrityError) -> None:
    db.add(casilla)

    with pytest.raises(error, match=restriccion):
        db.flush()

    db.rollback()


def test_unique_ficha_no_tiene_dos_clases_en_la_misma_casilla(db, datos):
    db.add(_casilla(datos))
    db.flush()

    otra = _casilla(datos, instructor=datos["instructor_2"], ambiente=datos["ambiente_b"])
    _assert_rechazada(db, otra, "uq_horarios_ficha_celda")


def test_unique_instructor_no_esta_en_dos_fichas_a_la_vez(db, datos):
    db.add(_casilla(datos))
    db.flush()

    otra = _casilla(datos, ficha_trimestre=datos["ft_2"], ambiente=datos["ambiente_b"])
    _assert_rechazada(db, otra, "uq_horarios_instructor_celda")


def test_unique_ambiente_no_se_usa_dos_veces_a_la_vez(db, datos):
    db.add(_casilla(datos))
    db.flush()

    otra = _casilla(datos, ficha_trimestre=datos["ft_2"], instructor=datos["instructor_2"])
    _assert_rechazada(db, otra, "uq_horarios_ambiente_celda")


def test_dos_clases_sincronicas_a_la_misma_hora_si_se_permiten(db, datos):
    # En un UNIQUE los NULL no chocan: dos fichas sin ambiente a la vez es válido
    sincronica = {"modalidad": ModalidadClase.SINCRONICO, "ambiente": None}
    db.add(_casilla(datos, **sincronica))
    db.add(_casilla(datos, ficha_trimestre=datos["ft_2"], instructor=datos["instructor_2"], **sincronica))
    db.flush()

    assert db.query(Horario).count() == 2


def test_check_presencial_exige_ambiente(db, datos):
    _assert_rechazada(db, _casilla(datos, ambiente=None), "ck_horarios_ambiente_modalidad")


def test_check_sincronica_no_lleva_ambiente(db, datos):
    casilla = _casilla(datos, modalidad=ModalidadClase.SINCRONICO)
    _assert_rechazada(db, casilla, "ck_horarios_ambiente_modalidad")


def test_not_null_la_casilla_necesita_instructor(db, datos):
    casilla = _casilla(datos, instructor=None)
    _assert_rechazada(db, casilla, "instructor_id")


def test_longitud_observacion_maximo_255_caracteres(db, datos):
    db.add(_casilla(datos, observacion="x" * 255))
    db.flush()

    otra = _casilla(datos, dia=datos["martes"], observacion="x" * 256)
    _assert_rechazada(db, otra, "value too long", error=DataError)


def test_llave_foranea_dia_inexistente(db, datos):
    casilla = _casilla(datos, dia=None)
    casilla.dia_id = 999_999
    _assert_rechazada(db, casilla, "dia_id")


def test_llave_foranea_compuesta_el_trimestre_debe_ser_el_de_la_ficha(db, datos):
    otro_trimestre = Trimestre(
        anio=2026,
        numero=4,
        fecha_inicio=date(2026, 10, 1),
        fecha_fin=date(2026, 12, 15),
        estado=EstadoTrimestre.PLANEACION,
    )
    db.add(otro_trimestre)
    db.flush()

    casilla = _casilla(datos, trimestre_id=otro_trimestre.id)
    _assert_rechazada(db, casilla, "fk_horarios_ficha_trimestre")
