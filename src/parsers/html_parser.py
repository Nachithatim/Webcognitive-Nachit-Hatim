from pathlib import Path

from bs4 import BeautifulSoup


def parse_html(file_path):
    """Extrait le titre et le texte utile d'un fichier HTML local."""
    path = Path(file_path)

    # Vérifier le fichier avant de tenter sa lecture.
    if not path.exists():
        raise FileNotFoundError(f"Le fichier n'existe pas : {path}")
    if path.suffix.lower() not in {".html", ".htm"}:
        raise ValueError(f"Le fichier doit avoir l'extension .html ou .htm : {path}")
    if not path.is_file():
        raise ValueError(f"Le chemin ne correspond pas à un fichier : {path}")

    try:
        html = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise RuntimeError(f"Impossible de lire le fichier HTML en UTF-8 : {path}") from error

    soup = BeautifulSoup(html, "html.parser")

    # Récupérer le titre séparément du contenu de la page.
    title = " ".join(soup.title.get_text().split()) if soup.title else ""

    # Retirer les éléments qui ne contribuent pas au texte utile.
    for element in soup.find_all(["script", "style", "nav", "footer", "header", "noscript"]):
        element.decompose()

    # Privilégier le contenu principal, puis le corps de la page.
    content = soup.find("main")
    if content is None:
        content = soup.body if soup.body is not None else soup

    # Écarter les métadonnées si le document ne possède pas de corps.
    if content is soup:
        for element in soup.find_all(["head", "title"]):
            element.decompose()

    # Réduire les espaces évidents sans utiliser de nettoyage Regex.
    lines = (" ".join(part.split()) for part in content.stripped_strings)
    text = "\n".join(line for line in lines if line)

    return {
        "filename": path.name,
        "format": "html",
        "title": title,
        "text": text,
    }
