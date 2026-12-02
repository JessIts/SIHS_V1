// @vitest-environment node
import { describe, expect, it } from 'vitest'

import type { UserRole } from '../../src/types/role.types'
import {
  canScheduleHorarios,
  HOME_BY_ROLE,
  isAdmin,
  isManager,
  ROLE_LABELS,
} from '../../src/utils/roles'

const TODOS_LOS_ROLES: UserRole[] = ['admin', 'coordinador', 'instructor', 'aprendiz', 'user']

describe('permisos por rol', () => {
  // Tabla de verdad: [rol, entra a gestión, es admin, programa horarios]
  it.each<[UserRole, boolean, boolean, boolean]>([
    ['admin', true, true, true],
    ['coordinador', true, false, true],
    ['instructor', false, false, false],
    ['aprendiz', false, false, false],
    ['user', false, false, false],
  ])('%s → gestión: %s, admin: %s, horarios: %s', (rol, gestion, admin, horarios) => {
    expect(isManager(rol)).toBe(gestion)
    expect(isAdmin(rol)).toBe(admin)
    expect(canScheduleHorarios(rol)).toBe(horarios)
  })

  it('sin sesión (rol indefinido) no tiene ningún permiso', () => {
    expect(isManager(undefined)).toBe(false)
    expect(isAdmin(undefined)).toBe(false)
    expect(canScheduleHorarios(undefined)).toBe(false)
  })
})

describe('HOME_BY_ROLE', () => {
  it.each<[UserRole, string]>([
    ['admin', '/admin'],
    ['coordinador', '/coordinador'],
    ['instructor', '/instructor'],
    ['aprendiz', '/aprendiz'],
    ['user', '/profile'],
  ])('%s entra a %s', (rol, ruta) => {
    expect(HOME_BY_ROLE[rol]).toBe(ruta)
  })
})

describe('ROLE_LABELS', () => {
  it('todos los roles tienen una etiqueta legible', () => {
    for (const rol of TODOS_LOS_ROLES) {
      expect(ROLE_LABELS[rol]).toBeTruthy()
    }
  })
})
