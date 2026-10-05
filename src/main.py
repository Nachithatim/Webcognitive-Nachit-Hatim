import json
from pathlib import Path

if __package__:
    from .parsers.pdf_parser import parse_pdf
    from .parsers.html_parser import parse_html
    from .parsers.docx_parser import parse_docx
    from .parsers.txt_parser import parse_txt
    from .preprocessing.cleaner import clean_text
else:
    from parsers.pdf_parser import parse_pdf
    from parsers.html_parser import parse_html
    from parsers.docx_parser import parse_docx
    from parsers.txt_parser import parse_txt
    from preprocessing.cleaner import clean_text


def main():
    """Traite le corpus et exporte les textes nettoyés en JSON."""
    root = Path(__file__).resolve().parent.parent
    output_path = root / "src" / "output" / "corpus_clean.json"
    parsers = {
        ".pdf": parse_pdf,
        ".html": parse_html,
        ".htm": parse_html,
        ".docx": parse_docx,
        ".txt": parse_txt,
    }

    # Rechercher les formats acceptés dans les quatre dossiers du corpus.
    files = sorted(
        path
        for folder in ("pdf", "html", "docx", "txt")
        for path in (root / "corpus" / folder).rglob("*")
        if path.is_file() and path.suffix.lower() in parsers
    )
    documents = []
    errors = []
    counts = dict.fromkeys(("pdf", "html", "docx", "txt"), 0)

    for path in files:
        source_path = path.relative_to(root).as_posix()
        try:
            document = parsers[path.suffix.lower()](path)

            # Nettoyer chaque page PDF en conservant sa numérotation.
            if document["format"] == "pdf":
                document["pages"] = [
                    {"page": page["page"], "text": clean_text(page["text"])}
                    for page in document["pages"]
                ]
                document["text"] = clean_text(
                    "\n\n".join(page["text"] for page in document["pages"])
                )
            else:
                document["text"] = clean_text(document["text"])

            # Garder les métadonnées du parser et ajouter les champs communs.
            document["id"] = len(documents) + 1
            document["source_path"] = source_path
            document["character_count"] = len(document["text"])
            counts[document["format"]] += 1
            documents.append(document)
        except Exception as error:
            # Conserver l'erreur et poursuivre le traitement du corpus.
            message = f"{type(error).__name__}: {error}"
            if error.__cause__ is not None:
                message += f" ({error.__cause__})"
            errors.append({"source_path": source_path, "error": message})
            print(f"Erreur pour {source_path}: {message}")

    result = {
        "metadata": {
            "theme": "RGPD et protection des données personnelles",
            "document_count": len(documents),
        },
        "documents": documents,
        "errors": errors,
    }

    # Exporter en UTF-8 sans échapper les accents français.
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as output_file:
        json.dump(result, output_file, ensure_ascii=False, indent=2)
        output_file.write("\n")

    print(f"Documents détectés : {len(files)}")
    print(f"Documents traités avec succès : {len(documents)}")
    print(f"Erreurs : {len(errors)}")
    print("\nRépartition :\n")
    for format_name, count in counts.items():
        print(f"{format_name.upper()} : {count}")
    print("\nFichier généré :")
    print(output_path.relative_to(root).as_posix())
    return result


if __name__ == "__main__":
    main()
