import { describe, expect, it } from 'vitest'

import type { UserRole } from '../../src/types/role.types'
import { NAVIGATION } from '../../src/utils/navigation'

function rutasDe(rol: UserRole): string[] {
  return NAVIGATION[rol].flatMap((seccion) => seccion.links.map((link) => link.to))
}

describe('menú por rol', () => {
  it('el admin ve usuarios y toda la gestión académica', () => {
    const rutas = rutasDe('admin')

    expect(rutas).toContain('/users')
    expect(rutas).toEqual(expect.arrayContaining([
      '/gestion/horarios',
      '/gestion/fichas',
      '/gestion/sedes',
      '/gestion/programas',
      '/gestion/trimestres',
    ]))
  })

  it('el coordinador ve horarios, fichas y sus ambientes, pero no usuarios ni catálogos', () => {
    const rutas = rutasDe('coordinador')

    expect(rutas).toEqual(expect.arrayContaining(['/gestion/horarios', '/gestion/fichas', '/gestion/ambientes']))
    for (const prohibida of ['/users', '/gestion/sedes', '/gestion/programas', '/gestion/trimestres']) {
      expect(rutas).not.toContain(prohibida)
    }
  })

  it.each<UserRole>(['instructor', 'aprendiz', 'user'])('%s no ve ninguna ruta de gestión ni de usuarios', (rol) => {
    const rutas = rutasDe(rol)

    expect(rutas.filter((ruta) => ruta.startsWith('/gestion') || ruta === '/users')).toEqual([])
  })

  it.each<UserRole>(['admin', 'coordinador', 'instructor', 'aprendiz', 'user'])('%s siempre puede ir a su perfil', (rol) => {
    expect(rutasDe(rol)).toContain('/profile')
  })
})
