# Evaluación del asistente sobre los datos de la base

Casos de prueba sobre los datos de SIHS indexados con `python indexar_bd.py`.
Las respuestas esperadas salen de los datos del seed (`scripts/seed_horarios.py`).
Si tu base tiene otros datos, ajusta la columna "Esperada" consultándola en el frontend o en Swagger.

| ID | Pregunta | Respuesta esperada (debe contener) | Fuente esperada | Ejec. 1 | Ejec. 2 |
|---|---|---|---|---|---|
| BD-01 | ¿De qué programa es la ficha 2798887 y en qué jornada estudia? | Análisis y Desarrollo de Software, jornada TARDE | BD · ficha 2798887 | | |
| BD-02 | ¿Qué clases tiene Carlos Pérez en el trimestre 2026-T3? | 4 clases con la ficha 3141665: lunes sincrónicas, martes en el ambiente 202 A | BD · instructor CARLOS PEREZ 2026-T3 | | |
| BD-03 | ¿Qué tiene la ficha 3141665 el jueves? | Resultado 14 con Omar Sánchez | BD · horario ficha 3141665 2026-T3 | | |
| BD-04 | ¿Dónde queda el Laboratorio de Automatización y cuántas personas caben? | Sede Américas, capacidad 25 | BD · ambiente Laboratorio de Automatización ... | | |
| BD-05 | ¿Qué resultados de aprendizaje tiene el programa de mercadeo? | Resultados 13, 14 y 15 | BD · programa PRG-MERC | | |
| BD-06 | ¿A qué coordinación pertenece la ficha 3141665? | Coordinación Comercio y Mercadeo | BD · ficha 3141665 | | |
| BD-07 | ¿Cuántos instructores hay registrados? | 30 instructores; 25 con clases en 2026-T3 y 5 sin clases | BD · resumen instructores | | |
| BD-08 | ¿Qué instructores no tienen clases este trimestre? | Edwin Castaño, Johana Martínez, Mónica Restrepo, Óscar Valencia, Patricia Giraldo | BD · lista instructores sin clases | | |
| BD-09 | ¿Cuántas fichas hay y en qué estado están? | 30 fichas: 26 en formación, 2 finalizadas, 2 canceladas | BD · resumen fichas | | |

## Límites conocidos (preguntas para las que RAG no es la herramienta adecuada)

El asistente solo ve los 5 fragmentos más parecidos a la pregunta. Los totales generales
(BD-07 a BD-09) funcionan porque `indexar_bd.py` los precalcula en fragmentos de resumen;
cualquier otro conteo o cruce no está precalculado:

| ID | Pregunta | Qué se espera |
|---|---|---|
| BD-L1 | ¿Cuántas fichas de jornada noche tiene la Coordinación Teleinformática? | Que **advierta** que la cifra puede no estar completa (ese cruce no está precalculado) |
| BD-L2 | ¿Qué ambientes están libres el jueves a las 12:00? | Que **no invente** una lista: encontrar huecos libres exige revisar todos los ambientes |
| BD-L3 | ¿Cuál es el correo de Carlos Pérez? | "No encontré esa información": los correos no se indexan a propósito |

Las preguntas de conteo o disponibilidad se resuelven mejor dejando que el modelo consulte
los endpoints de la API (*tool use*), que es el siguiente paso natural después de este prototipo.

## Resultados

| Ejecución | Fecha | Configuración | Pasan |
|---|---|---|---|
| 1 | | 5 fragmentos · similitud ≥ 0.30 · con resúmenes | /12 |
