import { describe, expect, it } from 'vitest'

import {
  ESTADO_FICHA_LABELS,
  ESTADO_TRIMESTRE_LABELS,
  MODALIDAD_CLASE_LABELS,
  MODALIDAD_FICHA_LABELS,
  toOptions,
} from '../../src/utils/labels'

describe('toOptions', () => {
  it('convierte un diccionario de etiquetas en opciones para un select, en el mismo orden', () => {
    expect(toOptions(MODALIDAD_CLASE_LABELS)).toEqual([
      { value: 'presencial', label: 'Presencial' },
      { value: 'sincronico', label: 'Sincrónico' },
    ])
  })

  it('los valores coinciden con los que espera la API', () => {
    // Si alguien cambia un valor (por ejemplo "en_formacion"), la API lo rechazaría
    expect(toOptions(ESTADO_FICHA_LABELS).map((o) => o.value)).toEqual(['en_formacion', 'finalizada', 'cancelada'])
    expect(toOptions(ESTADO_TRIMESTRE_LABELS).map((o) => o.value)).toEqual(['planeacion', 'activo', 'cerrado'])
    expect(toOptions(MODALIDAD_FICHA_LABELS).map((o) => o.value)).toEqual(['presencial', 'virtual', 'mixta'])
  })
})
