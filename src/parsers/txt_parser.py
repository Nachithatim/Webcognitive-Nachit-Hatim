from pathlib import Path


def parse_txt(file_path):
    """Lit tout le contenu d'un fichier texte encodé en UTF-8."""
    path = Path(file_path)

    # Vérifier le fichier avant de tenter sa lecture.
    if not path.exists():
        raise FileNotFoundError(f"Le fichier n'existe pas : {path}")
    if path.suffix.lower() != ".txt":
        raise ValueError(f"Le fichier doit avoir l'extension .txt : {path}")
    if not path.is_file():
        raise ValueError(f"Le chemin ne correspond pas à un fichier : {path}")

    try:
        # Conserver tout le texte, y compris les espaces et les fins de ligne.
        with path.open("r", encoding="utf-8", newline="") as txt_file:
            text = txt_file.read()
    except UnicodeDecodeError as error:
        raise ValueError(f"Le fichier contient un encodage UTF-8 invalide : {path}") from error
    except OSError as error:
        raise RuntimeError(f"Impossible de lire le fichier TXT : {path}") from error

    return {
        "filename": path.name,
        "format": "txt",
        "text": text,
    }
