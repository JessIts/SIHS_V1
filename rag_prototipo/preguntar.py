"""
Responde preguntas sobre los documentos indexados.

Uso:
    python preguntar.py "¿Cuál es el alcance del proyecto?"
    python preguntar.py            (modo interactivo; Enter vacío para salir)
    python preguntar.py --solo-busqueda "..."   (muestra los fragmentos, sin llamar a Claude)
"""

import sys
import textwrap

from anthropic import Anthropic, APIStatusError

from comun import conectar, variable, vectorizar

CANTIDAD = 5             # fragmentos que se le pasan al modelo
SIMILITUD_MINIMA = 0.30  # por debajo, el fragmento se considera irrelevante

INSTRUCCIONES = """Eres el asistente del Sistema de Información de Horarios (SIHS) del SENA.
Responde en español usando ÚNICAMENTE la información de los fragmentos que se te entregan.
Los fragmentos vienen de documentos PDF del proyecto o de los datos de la base de SIHS
(su fuente empieza por "BD ·"); los datos de la base son una foto del momento en que se indexaron.
- Cita la fuente de cada dato al final de la frase, así: [fuente].
- Si te piden contar o comparar muchos registros (por ejemplo, "cuántas fichas hay"), aclara que
  solo ves algunos fragmentos y que la cifra puede no estar completa.
- Si los fragmentos no contienen la respuesta, di exactamente: "No encontré esa información en los documentos."
- No inventes datos ni completes con conocimiento general.
- Sé breve y directo."""


def fuente(documento: str, pagina: int) -> str:
    """Los PDF se citan con página; los datos de la base (página 0), solo con su nombre."""

    return documento if pagina == 0 else f"{documento}, p. {pagina}"


def buscar(conexion, pregunta: str):
    vector = vectorizar([pregunta])[0]
    return conexion.execute(
        """
        SELECT documento, pagina, contenido, 1 - (embedding <=> %s) AS similitud
        FROM rag.fragmentos
        ORDER BY embedding <=> %s
        LIMIT %s
        """,
        (vector, vector, CANTIDAD),
    ).fetchall()


def responder(cliente: Anthropic, pregunta: str, fragmentos) -> str:
    contexto = "\n\n".join(
        f'<fragmento fuente="{fuente(doc, pag)}">\n{texto}\n</fragmento>'
        for doc, pag, texto, _ in fragmentos
    )
    respuesta = cliente.messages.create(
        model=variable("CLAUDE_MODEL"),
        max_tokens=800,
        system=INSTRUCCIONES,
        messages=[{
            "role": "user",
            "content": f"<fragmentos>\n{contexto}\n</fragmentos>\n\nPregunta: {pregunta}",
        }],
    )
    return respuesta.content[0].text


def mostrar_fragmentos(fragmentos) -> None:
    """Modo solo búsqueda: muestra el texto de los fragmentos en vez de una respuesta redactada."""

    for doc, pag, texto, similitud in fragmentos:
        print(f"\n[{fuente(doc, pag)}] (similitud {similitud:.2f})")
        print(textwrap.fill(texto, width=100, initial_indent="  ", subsequent_indent="  "))
    print()


def atender(conexion, cliente: Anthropic | None, pregunta: str) -> None:
    encontrados = buscar(conexion, pregunta)
    relevantes = [f for f in encontrados if f[3] >= SIMILITUD_MINIMA]

    print("\nFragmentos encontrados:")
    for doc, pag, _, similitud in encontrados:
        marca = "✓" if similitud >= SIMILITUD_MINIMA else "·"
        print(f"  {marca} {similitud:.2f}  {fuente(doc, pag)}")

    if not relevantes:
        # Sin contexto útil no se llama al modelo: se ahorra costo y no hay riesgo de que invente
        print("\nNo encontré esa información en los documentos.\n")
        return

    if cliente is None:
        mostrar_fragmentos(relevantes)
        return

    try:
        print("\n" + responder(cliente, pregunta, relevantes) + "\n")
    except APIStatusError as error:
        print(f"\n⚠ La API de Claude respondió {error.status_code}: {error.message}")
        print("Se muestran los fragmentos encontrados en su lugar:")
        mostrar_fragmentos(relevantes)


def main() -> None:
    argumentos = sys.argv[1:]
    solo_busqueda = "--solo-busqueda" in argumentos
    argumentos = [a for a in argumentos if a != "--solo-busqueda"]

    cliente = None if solo_busqueda else Anthropic(api_key=variable("ANTHROPIC_API_KEY"))

    with conectar() as conexion:
        if argumentos:
            atender(conexion, cliente, " ".join(argumentos))
            return

        while pregunta := input("Pregunta> ").strip():
            atender(conexion, cliente, pregunta)


if __name__ == "__main__":
    main()
