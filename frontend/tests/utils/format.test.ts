import { describe, expect, it } from 'vitest'

import {
  errorMessage,
  formatDate,
  formatHoras,
  formatPeriodo,
  formatTime,
  formatTrimestre,
} from '../../src/utils/format'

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

  it.each([null, undefined, ''])('muestra un guion cuando no hay hora (%s)', (valor) => {
    expect(formatTime(valor)).toBe('—')
  })
})

describe('formatTrimestre', () => {
  it('muestra año y número como AAAA-TN', () => {
    expect(formatTrimestre({ anio: 2026, numero: 3 })).toBe('2026-T3')
  })
})

describe('formatPeriodo', () => {
  it('une las dos fechas con formato DD/MM/AAAA', () => {
    const trimestre = { fecha_inicio: '2026-07-09', fecha_fin: '2026-09-28' }

    expect(formatPeriodo(trimestre)).toBe('09/07/2026 – 28/09/2026')
  })
})

describe('errorMessage', () => {
  it('usa el mensaje del error cuando es un Error', () => {
    expect(errorMessage(new Error('Ya existe esa ficha.'), 'Algo falló')).toBe('Ya existe esa ficha.')
  })

  it.each(['texto suelto', 42, null, undefined])(
    'usa el mensaje de respaldo cuando no es un Error (%s)',
    (valor) => {
      expect(errorMessage(valor, 'Algo falló')).toBe('Algo falló')
    },
  )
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