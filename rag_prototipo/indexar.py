"""
Indexa los PDF de documentos/: los lee, los parte en fragmentos,
calcula el vector de cada fragmento y los guarda en PostgreSQL (pgvector).

Uso:  python indexar.py
Se puede repetir: cada documento se reemplaza completo al volver a indexarlo.
"""

from pathlib import Path

from pypdf import PdfReader

from comun import Fragmento, conectar, limpiar, partir, vectorizar

CARPETA = Path(__file__).parent
DOCUMENTOS = CARPETA / "documentos"


def fragmentos_de(pdf: Path) -> list[Fragmento]:
    resultado: list[Fragmento] = []

    for numero, pagina in enumerate(PdfReader(pdf).pages, start=1):
        texto = limpiar(pagina.extract_text() or "")
        for orden, contenido in enumerate(partir(texto)):
            if len(contenido) >= 40:          # descarta restos sueltos (números de página, títulos solos)
                resultado.append(Fragmento(pdf.name, numero, orden, contenido))

    return resultado


def main() -> None:
    pdfs = sorted(DOCUMENTOS.glob("*.pdf"))
    if not pdfs:
        raise SystemExit(f"No hay PDF en {DOCUMENTOS}")

    with conectar() as conexion:
        conexion.execute((CARPETA / "01_esquema.sql").read_text(encoding="utf-8"))

        for pdf in pdfs:
            fragmentos = fragmentos_de(pdf)
            if not fragmentos:
                print(f"⚠ {pdf.name}: sin texto (¿PDF escaneado como imagen?)")
                continue

            vectores = vectorizar([f.contenido for f in fragmentos])

            with conexion.transaction():
                conexion.execute("DELETE FROM rag.fragmentos WHERE documento = %s", (pdf.name,))
                with conexion.cursor() as cursor:
                    cursor.executemany(
                        "INSERT INTO rag.fragmentos (documento, pagina, orden, contenido, embedding) "
                        "VALUES (%s, %s, %s, %s, %s)",
                        [
                            (f.documento, f.pagina, f.orden, f.contenido, vector)
                            for f, vector in zip(fragmentos, vectores, strict=True)
                        ],
                    )

            print(f"✓ {pdf.name}: {len(fragmentos)} fragmentos")

        total = conexion.execute("SELECT count(*) FROM rag.fragmentos").fetchone()[0]
        print(f"Total en la base: {total} fragmentos")


if __name__ == "__main__":
    main()
