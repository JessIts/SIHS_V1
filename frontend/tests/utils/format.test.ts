import { describe, expect, it } from 'vitest'

import { formatDate, formatHoras, formatTime } from '../../src/utils/format'

describe('formatDate', () => {
  it('convierte AAAA-MM-DD a DD/MM/AAAA sin correrse de día por la zona horaria', () => {
    // Arrange
    const fecha = '2026-07-09'

    // Act
    const resultado = formatDate(fecha)

    // Assert
    expect(resultado).toBe('09/07/2026')
  })

  it.each([null, undefined, ''])('muestra un guion cuando no hay fecha (%s)', (valor) => {
    expect(formatDate(valor)).toBe('—')
  })
})

describe('formatTime', () => {
  it('quita los segundos', () => {
    expect(formatTime('12:00:00')).toBe('12:00')
  })
})

describe('formatHoras', () => {
  it.each([
    [5, '5 h'],
    [2.5, '2.5 h'],
    [1.25, '1.3 h'],
  ])('%s horas se muestra como "%s"', (horas, esperado) => {
    expect(formatHoras(horas)).toBe(esperado)
  })
})