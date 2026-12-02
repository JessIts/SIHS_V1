/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    setupFiles: ['./tests/setup.ts'],
    // Solo tests/. Sin esto, Vitest intentaría correr también E2E/*.spec.ts
    include: ['tests/**/*.test.{ts,tsx}'],
    coverage: {
      include: ['src/**'],
      exclude: [
        'src/main.tsx',      // arranque de la app
        'src/types/**',      // solo tipos, no hay lógica
        'src/services/**',   // cliente HTTP: se prueba con MSW en la fase 4
        'src/**/*.css',      // estilos
        'src/assets/**',     // imágenes
      ],
      // Regla de trinquete: el umbral es la cobertura real redondeada hacia abajo y nunca baja
      thresholds: { statements: 5, branches: 2, functions: 7, lines: 5 },
    },
  },
})