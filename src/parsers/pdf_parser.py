from pathlib import Path

from pypdf import PdfReader


def parse_pdf(file_path):
    """Extrait le texte d'un PDF en conservant les numéros de page."""
    path = Path(file_path)

    # Vérifier le fichier avant de tenter sa lecture.
    if not path.exists():
        raise FileNotFoundError(f"Le fichier n'existe pas : {path}")
    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Le fichier doit avoir l'extension .pdf : {path}")
    if not path.is_file():
        raise ValueError(f"Le chemin ne correspond pas à un fichier : {path}")

    pages = []
    try:
        # Fermer le fichier automatiquement après la lecture.
        with path.open("rb") as pdf_file:
            reader = PdfReader(pdf_file)
            page_count = len(reader.pages)

            for page_number, page in enumerate(reader.pages, start=1):
                text = page.extract_text()

                # Ignorer les pages vides sans changer la numérotation.
                if text and text.strip():
                    pages.append({"page": page_number, "text": text})
    except Exception as error:
        raise RuntimeError(f"Impossible de lire le PDF : {path}") from error

    return {
        "filename": path.name,
        "format": "pdf",
        "page_count": page_count,
        "text": "\n\n".join(page["text"] for page in pages),
        "pages": pages,
    }
