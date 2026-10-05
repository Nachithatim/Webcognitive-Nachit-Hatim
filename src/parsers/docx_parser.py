from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph


def parse_docx(file_path):
    """Extrait les paragraphes et les tableaux d'un document Word."""
    path = Path(file_path)

    # Vérifier le fichier avant de tenter sa lecture.
    if not path.exists():
        raise FileNotFoundError(f"Le fichier n'existe pas : {path}")
    if path.suffix.lower() != ".docx":
        raise ValueError(f"Le fichier doit avoir l'extension .docx : {path}")
    if not path.is_file():
        raise ValueError(f"Le chemin ne correspond pas à un fichier : {path}")

    try:
        # Ouvrir le document en lecture et fermer le fichier automatiquement.
        with path.open("rb") as docx_file:
            document = Document(docx_file)
    except Exception as error:
        raise RuntimeError(f"Impossible de lire le document DOCX : {path}") from error

    parts = []
    paragraph_count = 0
    table_count = len(document.tables)

    # Conserver l'ordre des paragraphes et des tableaux dans le document.
    for block in document.iter_inner_content():
        if isinstance(block, Paragraph):
            text = block.text.strip()
            if text:
                parts.append(text)
                paragraph_count += 1
        elif isinstance(block, Table):
            # Séparer les cellules par des tabulations et les lignes par des retours.
            for row in block.rows:
                cells = [cell.text.strip() for cell in row.cells]
                if any(cells):
                    parts.append("\t".join(cells))

    return {
        "filename": path.name,
        "format": "docx",
        "paragraph_count": paragraph_count,
        "table_count": table_count,
        "text": "\n".join(parts),
    }
