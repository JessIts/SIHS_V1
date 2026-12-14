"""
Indexa los DATOS de SIHS (tablas de la base) para el asistente RAG.

Convierte cada registro importante en un texto legible ("documento") y lo guarda
en rag.fragmentos, igual que los PDF:
  - una ficha: programa, coordinación, jornada, modalidad, estado y fechas
  - el horario de cada ficha en cada trimestre (casilla por casilla)
  - las clases de cada instructor en cada trimestre
  - cada ambiente: sede, capacidad, coordinación y su ocupación
  - cada programa con sus competencias y resultados de aprendizaje
  - resúmenes con totales y listas (para preguntas como "¿cuántos instructores hay?")

Uso:  python indexar_bd.py
Es una FOTO de la base: si cambian los datos, hay que volver a ejecutarlo.
Solo se indexan registros activos y nunca correos, teléfonos, documentos ni contraseñas.
"""

from collections import defaultdict

from comun import TAMANO_FRAGMENTO, Fragmento, conectar, vectorizar

PREFIJO = "BD · "   # así se distinguen de los PDF (y se reemplazan juntos al reindexar)

ETIQUETAS = {
    "presencial": "presencial",
    "sincronico": "sincrónica",
    "virtual": "virtual",
    "mixta": "mixta",
    "en_formacion": "en formación",
    "finalizada": "finalizada",
    "cancelada": "cancelada",
    "planeacion": "en planeación",
    "activo": "activo",
    "cerrado": "cerrado",
}


def etiqueta(valor) -> str:
    return ETIQUETAS.get(str(valor), str(valor))


def fecha(valor) -> str:
    return valor.strftime("%d/%m/%Y")


def hora(valor) -> str:
    return valor.strftime("%H:%M")


def trimestre(anio, numero, estado) -> str:
    return f"{anio}-T{numero} ({etiqueta(estado)})"


def plural(cantidad: int, palabra: str) -> str:
    return f"{cantidad} {palabra}" + ("" if cantidad == 1 else "s")


def empaquetar(encabezado: str, items: list[str], tamano: int = TAMANO_FRAGMENTO) -> list[str]:
    """Agrupa los ítems en fragmentos y repite el encabezado en cada uno."""

    if not items:
        return [encabezado]

    fragmentos, actual = [], []
    for item in items:
        candidato = f"{encabezado} {'; '.join([*actual, item])}."
        if actual and len(candidato) > tamano:
            fragmentos.append(f"{encabezado} {'; '.join(actual)}.")
            actual = []
        actual.append(item)
    fragmentos.append(f"{encabezado} {'; '.join(actual)}.")
    return fragmentos


# ----------------------------------------------------------------------
# Consultas: cada una devuelve (título, ítems, encabezado) por registro


def textos_fichas(conexion):
    filas = conexion.execute(
        """
        SELECT f.codigo, p.codigo, p.nombre, c.nombre, j.nombre,
               f.modalidad, f.estado, f.fecha_inicio, f.fecha_fin
        FROM fichas f
        JOIN programas p ON p.id = f.programa_id
        LEFT JOIN coordinaciones c ON c.id = p.coordinacion_id
        JOIN jornadas j ON j.id = f.jornada_id
        WHERE f.is_active
        ORDER BY f.codigo
        """
    ).fetchall()

    for codigo, prog_cod, prog_nom, coord, jornada, modalidad, estado, inicio, fin in filas:
        yield (
            f"ficha {codigo}",
            [],
            f"La ficha {codigo} pertenece al programa {prog_nom} (código {prog_cod}) "
            f"de la {coord or 'coordinación sin asignar'}. Jornada {jornada}, modalidad {etiqueta(modalidad)}, "
            f"estado {etiqueta(estado)}. Formación del {fecha(inicio)} al {fecha(fin)}.",
        )


CASILLAS = """
    SELECT f.codigo, t.anio, t.numero, t.estado, ft.trimestre_ficha, ft.horas_semanales,
           d.numero, d.nombre, fh.orden, fh.hora_inicio, fh.hora_fin,
           r.codigo, r.descripcion, u.name, h.modalidad,
           a.nombre, s.nombre, h.observacion
    FROM horarios h
    JOIN fichas_trimestre ft ON ft.id = h.ficha_trimestre_id
    JOIN fichas f ON f.id = ft.ficha_id
    JOIN trimestres t ON t.id = h.trimestre_id
    JOIN dias_semana d ON d.id = h.dia_id
    JOIN franjas_horarias fh ON fh.id = h.franja_id
    JOIN resultados_aprendizaje r ON r.id = h.resultado_id
    JOIN users u ON u.id = h.instructor_id
    LEFT JOIN ambientes a ON a.id = h.ambiente_id
    LEFT JOIN sedes s ON s.id = a.sede_id
    WHERE h.is_active
    ORDER BY t.anio, t.numero, d.numero, fh.orden
"""


def _lugar(modalidad, ambiente, sede) -> str:
    return "sincrónica (virtual)" if str(modalidad) == "sincronico" else f"en el ambiente {ambiente} de la {sede}"


def textos_horarios(casillas):
    """El horario completo de cada ficha en cada trimestre."""

    grupos = defaultdict(list)
    for c in casillas:
        grupos[(c[0], c[1], c[2], c[3], c[4], c[5])].append(c)

    for (ficha, anio, numero, estado, trim_ficha, horas), filas in grupos.items():
        clases = [
            f"{c[7]} de {hora(c[9])} a {hora(c[10])}: resultado {c[11]} ({c[12]}) con {c[13]}, "
            f"{_lugar(c[14], c[15], c[16])}" + (f" — {c[17]}" if c[17] else "")
            for c in filas
        ]
        yield (
            f"horario ficha {ficha} {anio}-T{numero}",
            clases,
            f"Horario de la ficha {ficha} en el trimestre {trimestre(anio, numero, estado)} "
            f"(su trimestre {trim_ficha} de formación, {horas} horas semanales). Clases:",
        )


def textos_instructores(casillas):
    """Las clases de cada instructor en cada trimestre."""

    grupos = defaultdict(list)
    for c in casillas:
        grupos[(c[13], c[1], c[2], c[3])].append(c)

    for (instructor, anio, numero, estado), filas in grupos.items():
        clases = [
            f"{c[7]} de {hora(c[9])} a {hora(c[10])} con la ficha {c[0]}, {_lugar(c[14], c[15], c[16])}"
            for c in filas
        ]
        yield (
            f"instructor {instructor} {anio}-T{numero}",
            clases,
            f"El instructor {instructor} tiene {plural(len(filas), 'clase')} en el trimestre "
            f"{trimestre(anio, numero, estado)}:",
        )


def textos_ambientes(conexion, casillas):
    ocupacion = defaultdict(list)
    for c in casillas:
        if c[15]:
            ocupacion[(c[15], c[16])].append(
                f"{c[7]} {hora(c[9])}-{hora(c[10])} ficha {c[0]} ({c[1]}-T{c[2]})"
            )

    filas = conexion.execute(
        """
        SELECT a.nombre, s.nombre, s.direccion, a.capacidad, c.nombre
        FROM ambientes a
        JOIN sedes s ON s.id = a.sede_id
        LEFT JOIN coordinaciones c ON c.id = a.coordinacion_id
        WHERE a.is_active
        ORDER BY s.nombre, a.nombre
        """
    ).fetchall()

    for ambiente, sede, direccion, capacidad, coord in filas:
        usos = ocupacion.get((ambiente, sede), [])
        yield (
            f"ambiente {ambiente} {sede}",
            usos,
            f"El ambiente {ambiente} está en la {sede} ({direccion}), "
            f"con capacidad para {capacidad if capacidad else 'un número no registrado de'} personas, "
            f"asignado a la {coord or 'ninguna coordinación'}. "
            + ("Ocupación:" if usos else "No tiene clases programadas."),
        )


def textos_programas(conexion):
    filas = conexion.execute(
        """
        SELECT p.codigo, p.nombre, p.nivel, c.nombre, comp.codigo, comp.descripcion,
               r.codigo, r.descripcion
        FROM programas p
        LEFT JOIN coordinaciones c ON c.id = p.coordinacion_id
        LEFT JOIN competencias comp ON comp.programa_id = p.id AND comp.is_active
        LEFT JOIN resultados_aprendizaje r ON r.competencia_id = comp.id AND r.is_active
        WHERE p.is_active
        ORDER BY p.codigo, comp.codigo, r.codigo
        """
    ).fetchall()

    programas = {}
    for p_cod, p_nom, nivel, coord, c_cod, c_desc, r_cod, r_desc in filas:
        prog = programas.setdefault(p_cod, {"nombre": p_nom, "nivel": nivel, "coord": coord, "comp": {}})
        if c_cod:
            comp = prog["comp"].setdefault(c_cod, {"desc": c_desc, "res": []})
            if r_cod:
                comp["res"].append(f"{r_cod}: {r_desc}")

    for p_cod, prog in programas.items():
        competencias = [
            f"competencia {c_cod} ({c['desc']}) con resultados {', '.join(c['res']) or 'ninguno'}"
            for c_cod, c in prog["comp"].items()
        ]
        yield (
            f"programa {p_cod}",
            competencias,
            f"El programa {prog['nombre']} (código {p_cod}, nivel {prog['nivel'] or 'no registrado'}) "
            f"pertenece a la {prog['coord'] or 'coordinación sin asignar'}. "
            + ("Competencias:" if competencias else "No tiene competencias registradas."),
        )



ROLES = {
    "admin": ("administrador", "administradores"),
    "coordinador": ("coordinador", "coordinadores"),
    "instructor": ("instructor", "instructores"),
    "aprendiz": ("aprendiz", "aprendices"),
    "user": ("usuario sin rol asignado", "usuarios sin rol asignado"),
}


def estado_plural(estado, n: int) -> str:
    texto = etiqueta(estado)
    return texto if n == 1 or texto.startswith("en ") else f"{texto}s"


def _cantidad(n: int, singular: str, plural_: str) -> str:
    return f"{n} {singular if n == 1 else plural_}"


def textos_resumen(conexion, casillas):
    """Totales y listas precalculados para preguntas de conteo ("¿cuántos…?", "¿cuáles son…?").

    Una búsqueda por similitud solo ve unos pocos fragmentos y no puede contar:
    por eso los totales se calculan aquí con SQL y se guardan como texto.
    """

    def contar(sql: str) -> int:
        return conexion.execute(sql).fetchone()[0]

    # Usuarios por rol
    por_rol = dict(conexion.execute(
        "SELECT role, count(*) FROM users WHERE is_active GROUP BY role"
    ).fetchall())
    usuarios = [
        _cantidad(por_rol.get(rol, 0), *nombres) for rol, nombres in ROLES.items() if por_rol.get(rol, 0)
    ]
    yield (
        "resumen usuarios",
        [],
        f"Cantidad de usuarios registrados en SIHS: hay {sum(por_rol.values())} usuarios activos en total: "
        + ", ".join(usuarios) + ".",
    )

    # Instructores: total, con clases y sin clases en el trimestre activo
    instructores = [n for (n,) in conexion.execute(
        "SELECT name FROM users WHERE is_active AND role = 'instructor' ORDER BY name"
    ).fetchall()]
    activo = conexion.execute(
        "SELECT anio, numero FROM trimestres WHERE is_active AND estado = 'activo' ORDER BY anio, numero LIMIT 1"
    ).fetchone()

    if activo:
        anio, numero = activo
        con_clases = sorted({c[13] for c in casillas if (c[1], c[2]) == (anio, numero)})
        sin_clases = [n for n in instructores if n not in con_clases]
        yield (
            "resumen instructores",
            [],
            "Cantidad de instructores registrados en SIHS: hay "
            f"{_cantidad(len(instructores), 'instructor', 'instructores')} registrados y activos. "
            f"En el trimestre activo {anio}-T{numero}, "
            f"{_cantidad(len(con_clases), 'tiene', 'tienen')} clases programadas y "
            f"{_cantidad(len(sin_clases), 'no tiene', 'no tienen')} ninguna clase.",
        )
        if sin_clases:
            yield (
                "lista instructores sin clases",
                sin_clases,
                f"Instructores sin clases programadas en el trimestre activo {anio}-T{numero}:",
            )

    yield (
        "lista instructores",
        instructores,
        f"Lista de los {len(instructores)} instructores registrados en SIHS:",
    )

    coordinadores = conexion.execute(
        """
        SELECT u.name, c.nombre FROM users u
        LEFT JOIN coordinaciones c ON c.id = u.coordinacion_id
        WHERE u.is_active AND u.role = 'coordinador' ORDER BY u.name
        """
    ).fetchall()
    if coordinadores:
        yield (
            "lista coordinadores",
            [f"{nombre} ({coord or 'sin coordinación asignada'})" for nombre, coord in coordinadores],
            f"Coordinadores registrados en SIHS ({len(coordinadores)}):",
        )

    # Fichas por coordinación y por estado
    total_fichas = contar("SELECT count(*) FROM fichas WHERE is_active")
    por_coord = conexion.execute(
        """
        SELECT coalesce(c.nombre, 'sin coordinación'), count(*), string_agg(f.codigo, ', ' ORDER BY f.codigo)
        FROM fichas f JOIN programas p ON p.id = f.programa_id
        LEFT JOIN coordinaciones c ON c.id = p.coordinacion_id
        WHERE f.is_active GROUP BY 1 ORDER BY 1
        """
    ).fetchall()
    por_estado = conexion.execute(
        "SELECT estado, count(*) FROM fichas WHERE is_active GROUP BY 1 ORDER BY 1"
    ).fetchall()
    yield (
        "resumen fichas",
        [f"{coord}: {_cantidad(n, 'ficha', 'fichas')} ({codigos})" for coord, n, codigos in por_coord],
        f"Cantidad de fichas registradas en SIHS: hay {_cantidad(total_fichas, 'ficha', 'fichas')} activas ("
        + ", ".join(f"{n} {estado_plural(estado, n)}" for estado, n in por_estado)
        + "). Fichas por coordinación:",
    )

    # Ambientes por sede
    por_sede = conexion.execute(
        """
        SELECT s.nombre, count(*), string_agg(a.nombre, ', ' ORDER BY a.nombre)
        FROM ambientes a JOIN sedes s ON s.id = a.sede_id
        WHERE a.is_active GROUP BY 1 ORDER BY 1
        """
    ).fetchall()
    yield (
        "resumen ambientes",
        [f"{sede}: {_cantidad(n, 'ambiente', 'ambientes')} ({nombres})" for sede, n, nombres in por_sede],
        f"Cantidad de ambientes registrados en SIHS: hay "
        f"{_cantidad(sum(n for _, n, _ in por_sede), 'ambiente', 'ambientes')} activos en "
        f"{_cantidad(len(por_sede), 'sede', 'sedes')}. Ambientes por sede:",
    )

    # Catálogos
    catalogos = [
        ("coordinaciones", "coordinación", "coordinaciones"),
        ("programas", "programa", "programas"),
        ("sedes", "sede", "sedes"),
        ("trimestres", "trimestre", "trimestres"),
        ("horarios", "clase programada", "clases programadas"),
    ]
    conteos = [
        _cantidad(contar(f"SELECT count(*) FROM {tabla} WHERE is_active"), singular, plural_)
        for tabla, singular, plural_ in catalogos
    ]
    yield (
        "resumen catalogos",
        [],
        "Cantidad de registros de los catálogos de SIHS: " + ", ".join(conteos[:-1]) + f" y {conteos[-1]}.",
    )


def generar(conexion) -> list[Fragmento]:
    """Todos los fragmentos de la base. Separado del guardado para poder probarlo sin pgvector."""

    casillas = conexion.execute(CASILLAS).fetchall()
    registros = [
        *textos_fichas(conexion),
        *textos_horarios(casillas),
        *textos_instructores(casillas),
        *textos_ambientes(conexion, casillas),
        *textos_programas(conexion),
        *textos_resumen(conexion, casillas),
    ]
    return [
        Fragmento(PREFIJO + titulo, 0, orden, contenido)
        for titulo, items, encabezado in registros
        for orden, contenido in enumerate(empaquetar(encabezado, items))
    ]


def main() -> None:
    with conectar() as conexion:
        fragmentos = generar(conexion)
        vectores = vectorizar([f.contenido for f in fragmentos])

        with conexion.transaction():
            # Reemplaza la foto anterior de la base completa
            conexion.execute("DELETE FROM rag.fragmentos WHERE documento LIKE %s", (PREFIJO + "%",))
            with conexion.cursor() as cursor:
                cursor.executemany(
                    "INSERT INTO rag.fragmentos (documento, pagina, orden, contenido, embedding) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    [
                        (f.documento, f.pagina, f.orden, f.contenido, v)
                        for f, v in zip(fragmentos, vectores, strict=True)
                    ],
                )

        registros = len({f.documento for f in fragmentos})
        print(f"✓ {registros} registros de la base → {len(fragmentos)} fragmentos")


if __name__ == "__main__":
    main()
