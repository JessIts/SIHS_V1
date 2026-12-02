import { beforeEach, describe, expect, it, vi } from 'vitest'

import {
  competenciasService,
  fichasService,
  programasService,
  sedesService,
  trimestresService,
} from '../../src/services/academic.service'
import { getUsers } from '../../src/services/users.service'
import {
  opcionesAprendices,
  opcionesCompetencias,
  opcionesFichas,
  opcionesInstructores,
  opcionesProgramas,
  opcionesSedes,
  opcionesTrimestres,
} from '../../src/utils/options'

// Doble de prueba (stub): los servicios no llaman al backend, devuelven datos fijos
vi.mock('../../src/services/academic.service', () => {
  const servicio = () => ({ listAll: vi.fn() })

  return {
    sedesService: servicio(),
    coordinacionesService: servicio(),
    programasService: servicio(),
    competenciasService: servicio(),
    resultadosService: servicio(),
    jornadasService: servicio(),
    trimestresService: servicio(),
    fichasService: servicio(),
  }
})

vi.mock('../../src/services/users.service', () => ({ getUsers: vi.fn() }))

describe('cargadores de opciones', () => {
  beforeEach(() => {
    vi.resetAllMocks()
  })

  it('sedes: el valor es el uuid y la etiqueta el nombre', async () => {
    vi.mocked(sedesService.listAll).mockResolvedValue([{ uuid: 's-1', nombre: 'Sede Norte' }] as never)

    expect(await opcionesSedes()).toEqual([{ value: 's-1', label: 'Sede Norte' }])
  })

  it('programas: "código · nombre"', async () => {
    vi.mocked(programasService.listAll).mockResolvedValue([
      { uuid: 'p-1', codigo: 'PRG-01', nombre: 'MERCADEO' },
    ] as never)

    expect(await opcionesProgramas()).toEqual([{ value: 'p-1', label: 'PRG-01 · MERCADEO' }])
  })

  it('competencias: incluye el código del programa', async () => {
    vi.mocked(competenciasService.listAll).mockResolvedValue([
      { uuid: 'c-1', codigo: 'C1', descripcion: 'Atender clientes', programa: { codigo: 'PRG-01' } },
    ] as never)

    expect(await opcionesCompetencias()).toEqual([{ value: 'c-1', label: 'PRG-01 · C1 · Atender clientes' }])
  })

  it('trimestres: "AAAA-TN (estado)"', async () => {
    vi.mocked(trimestresService.listAll).mockResolvedValue([
      { uuid: 't-1', anio: 2026, numero: 3, estado: 'activo' },
    ] as never)

    expect(await opcionesTrimestres()).toEqual([{ value: 't-1', label: '2026-T3 (activo)' }])
  })

  it('fichas: "código · programa"', async () => {
    vi.mocked(fichasService.listAll).mockResolvedValue([
      { uuid: 'f-1', codigo: '3141665', programa: { nombre: 'MERCADEO' } },
    ] as never)

    expect(await opcionesFichas()).toEqual([{ value: 'f-1', label: '3141665 · MERCADEO' }])
  })

  it.each([
    ['instructor', opcionesInstructores],
    ['aprendiz', opcionesAprendices],
  ] as const)('pide al backend solo usuarios con rol "%s"', async (rol, cargar) => {
    // Arrange
    vi.mocked(getUsers).mockResolvedValue({
      items: [{ uuid: 'u-1', name: 'Carlos Pérez', document_number: '1000000001' }],
    } as never)

    // Act
    const opciones = await cargar()

    // Assert: estado (lo que devuelve) y comportamiento (cómo llamó al servicio)
    expect(opciones).toEqual([{ value: 'u-1', label: 'Carlos Pérez · 1000000001' }])
    expect(getUsers).toHaveBeenCalledWith(1, 100, rol)
  })
})
