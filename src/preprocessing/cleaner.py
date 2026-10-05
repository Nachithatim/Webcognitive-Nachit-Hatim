import re


def clean_text(text):
    """Normalise les espaces du texte en conservant les mots et les accents."""
    if text is None:
        return ""
    if not isinstance(text, str):
        raise TypeError("Le texte doit être une chaîne de caractères ou None.")

    # Uniformiser les retours à la ligne et remplacer les tabulations.
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\t", " ")

    # Réduire les espaces dans chaque ligne sans supprimer les retours.
    lines = []
    for line in text.split("\n"):
        line = re.sub(r"[^\S\n]+", " ", line).strip()
        # Retirer les espaces avant les signes de ponctuation simples.
        line = re.sub(r" +([,.;:!?])", r"\1", line)
        lines.append(line)

    # Conserver au maximum une ligne vide entre les blocs de texte.
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


if __name__ == "__main__":
    # Vérifier les espaces, les lignes vides et les accents français.
    example = (
        "  Bonjour   à   tous ,\tvoici un résumé !  \r\n"
        "\r\n\r\n\r\n"
        "\tÉléonore   étudie\tla sécurité ;  \r"
        "  Déjà  prête : oui . Pourquoi ?  "
    )
    expected = (
        "Bonjour à tous, voici un résumé!\n\n"
        "Éléonore étudie la sécurité;\n"
        "Déjà prête: oui. Pourquoi?"
    )
    cleaned = clean_text(example)
    assert cleaned == expected
    assert clean_text(None) == ""
    assert clean_text("") == ""

    # Vérifier qu'une entrée de type incorrect est refusée.
    try:
        clean_text(123)
    except TypeError:
        pass
    else:
        raise AssertionError("Une entrée numérique doit lever TypeError.")

    # Afficher les caractères invisibles pour rendre le nettoyage lisible.
    print("Avant nettoyage :")
    print(repr(example))
    print("Après nettoyage :")
    print(cleaned)
    print("Tests : réussis.")
