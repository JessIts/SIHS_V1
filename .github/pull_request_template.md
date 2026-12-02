## ¿Qué prueba o cambia este PR?
<!-- Describe el comportamiento, no el código. -->

## Capa trabajada
<!-- Front / API / BD / E2E / CI -->

## Checklist
- [ ] Los tests siguen el patrón AAA (Arrange, Act, Assert)
- [ ] Los nombres de los tests describen el comportamiento esperado
- [ ] Hice fallar cada test nuevo al menos una vez (mutante) para comprobar que detecta el error
- [ ] Los tests pasan en local (`pytest` / `pnpm test`)
- [ ] El linter pasa (`ruff check .` / `pnpm lint`)
- [ ] No hay credenciales ni datos reales en los tests
- [ ] El CI está en verde antes de fusionar

## Mutantes comprobados
| Mutante | Test que lo detecta |
|---|---|
| | |

## Defectos relacionados
<!-- closes #N si este PR corrige un issue -->

## ¿Cómo lo ejecuto?
    cd backend && pytest --cov
    cd frontend && pnpm test