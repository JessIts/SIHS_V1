import { describe, expect, it } from 'vitest'

import {
  integer,
  list,
  optionalInteger,
  optionalText,
  text,
  toSelectOptions,
} from '../../src/utils/form'

describe('text', () => {
  it('quita los espacios sobrantes', () => {
    expect(text({ nombre: '  Sede Norte  ' }, 'nombre')).toBe('Sede Norte')
  })

  it.each([
    ['un campo que no existe', {}],
    ['un campo de selección múltiple', { nombre: ['a', 'b'] }],
  ])('devuelve texto vacío para %s', (_caso, values) => {
    expect(text(values, 'nombre')).toBe('')
  })
})

describe('optionalText', () => {
  it.each(['', '   '])('convierte "%s" en null', (valor) => {
    expect(optionalText({ observacion: valor }, 'observacion')).toBeNull()
  })

  it('conserva el texto cuando hay algo escrito', () => {
    expect(optionalText({ observacion: ' Llevar portátil ' }, 'observacion')).toBe('Llevar portátil')
  })
})

describe('integer', () => {
  it('convierte el texto del formulario en número', () => {
    expect(integer({ capacidad: ' 30 ' }, 'capacidad')).toBe(30)
  })

  it('devuelve NaN si el campo está vacío', () => {
    expect(integer({ capacidad: '' }, 'capacidad')).toBeNaN()
  })
})

describe('optionalInteger', () => {
  it.each<[string, number | null]>([
    ['', null],
    ['   ', null],
    ['0', 0],
    ['1000', 1000],
  ])('"%s" → %s', (valor, esperado) => {
    expect(optionalInteger({ capacidad: valor }, 'capacidad')).toBe(esperado)
  })
})

describe('list', () => {
  it('devuelve la lista de valores seleccionados', () => {
    expect(list({ sedes: ['a', 'b'] }, 'sedes')).toEqual(['a', 'b'])
  })

  it.each([
    ['un texto', { sedes: 'a' }],
    ['un campo que no existe', {}],
  ])('devuelve lista vacía para %s', (_caso, values) => {
    expect(list(values, 'sedes')).toEqual([])
  })
})

describe('toSelectOptions', () => {
  it('usa el uuid como valor y la función para la etiqueta', () => {
    const sedes = [
      { uuid: 'u-1', nombre: 'Sede Norte' },
      { uuid: 'u-2', nombre: 'Sede Sur' },
    ]

    expect(toSelectOptions(sedes, (sede) => sede.nombre)).toEqual([
      { value: 'u-1', label: 'Sede Norte' },
      { value: 'u-2', label: 'Sede Sur' },
    ])
  })

  it('devuelve una lista vacía si no hay elementos', () => {
    expect(toSelectOptions([], () => 'x')).toEqual([])
  })
})
