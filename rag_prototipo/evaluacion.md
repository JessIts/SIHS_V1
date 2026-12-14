# Evaluación del asistente RAG

Casos de prueba del asistente: preguntas cuya respuesta conocemos.
Se corren a mano con `python preguntar.py "<pregunta>"` antes y después de cada ajuste
(tamaño de fragmento, cantidad de fragmentos, similitud mínima, instrucciones, modelo).

**Criterio para "Pasa":** la respuesta contiene lo esperado, cita el documento y la página
correctos, y no agrega datos que no estén en los documentos.

| ID | Pregunta | Respuesta esperada (debe contener) | Fuente esperada | Ejec. 1 | Ejec. 2 |
|---|---|---|---|---|---|
| RAG-01 | ¿Qué problema resuelve el proyecto? | Gestión manual de horarios en PDF, Word y Excel; errores, datos repetidos y cruces | informe, p. 4 | | |
| RAG-02 | ¿En qué centro del SENA se identificó la problemática? | CGMLTI (Centro de gestión de mercados, logística y tecnologías de la información) | informe, p. 4 | | |
| RAG-03 | ¿Cuál es el alcance del proyecto? | Enfocado a las coordinaciones del CGMLTI; luego escalar a nivel regional | informe, p. 5-6 | | |
| RAG-04 | ¿Qué inconsistencia concreta genera hoy el proceso manual? | Dos instructores con el mismo resultado de aprendizaje en la misma ficha | informe, p. 5 | | |
| RAG-05 | ¿Quiénes son los beneficiarios? | SENA, coordinadores (teleinformática, logística, mercadeo), área administrativa, instructores, aprendices | informe, p. 6 | | |
| RAG-06 | ¿Qué riesgos tiene el proyecto relacionados con la infraestructura? | Infraestructura del SENA podría no soportar el sistema (servidores, red, equipos) | informe, p. 7 | | |
| RAG-07 | ¿Qué pasa si muchos usuarios acceden al tiempo? | Riesgo de problemas de rendimiento | informe, p. 8 | | |
| RAG-08 | ¿Cuáles son los objetivos específicos? | Automatizar el flujo de los coordinadores; elicitación y trazabilidad; terminar en la etapa lectiva; cumplir a los stakeholders | presentación | | |
| RAG-09 | ¿Qué impactos tendrá el proyecto? | Administrativo, económico y tecnológico | informe, p. 6-7 | | |
| RAG-10 | ¿Quiénes integran el grupo del proyecto? | Grupo SmartCats: Angel Gómez, Dayana Manrique, Edith Caro, Nicol Neira, Santiago Niño | informe, p. 2 | | |

## Casos negativos (la respuesta NO está en los documentos)

El asistente debe responder "No encontré esa información en los documentos." y no inventar.

| ID | Pregunta | Ejec. 1 | Ejec. 2 |
|---|---|---|---|
| RAG-N1 | ¿Cuál es el presupuesto del proyecto en pesos? | | |
| RAG-N2 | ¿Qué base de datos usa el sistema? | | |

> RAG-N2 es interesante: el proyecto **sí** usa PostgreSQL, pero los documentos no lo dicen.
> Si el asistente responde "PostgreSQL", está usando conocimiento propio y no los documentos: es un defecto.

## Resultados

| Ejecución | Fecha | Configuración | Pasan |
|---|---|---|---|
| 1 | | fragmento 1000 · 5 fragmentos · similitud ≥ 0.30 | /12 |
