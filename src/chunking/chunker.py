import re


def chunk_text(text, chunk_size=500, overlap=100):
    """Découpe le texte avec chevauchement et positions dans le texte original."""
    if not isinstance(text, str):
        raise TypeError("text doit être une chaîne de caractères.")
    if not isinstance(chunk_size, int) or isinstance(chunk_size, bool):
        raise TypeError("chunk_size doit être un entier.")
    if not isinstance(overlap, int) or isinstance(overlap, bool):
        raise TypeError("overlap doit être un entier.")
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Il faut chunk_size > 0 et 0 <= overlap < chunk_size.")

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))

        # Chercher une coupure naturelle dans la seconde moitié du morceau.
        if end < len(text):
            lower = start + max(chunk_size // 2, overlap + 1)
            window = text[lower:end]
            for pattern in (r"[.!?](?=\s)", r"\n", r"\s"):
                matches = list(re.finditer(pattern, window))
                if matches:
                    end = lower + matches[-1].end()
                    break

        # Ajuster les positions après retrait des espaces aux extrémités.
        raw = text[start:end]
        content = raw.strip()
        if content:
            content_start = start + len(raw) - len(raw.lstrip())
            content_end = end - (len(raw) - len(raw.rstrip()))
            chunks.append({
                "chunk_id": len(chunks) + 1,
                "text": content,
                "start_char": content_start,
                "end_char": content_end,
                "character_count": len(content),
            })

        if end == len(text):
            break

        # Reculer d'environ overlap caractères sans débuter au milieu d'un mot.
        next_start = max(start + 1, end - overlap)
        if overlap:
            while (
                next_start > start + 1
                and not text[next_start - 1].isspace()
                and not text[next_start].isspace()
            ):
                next_start -= 1
        start = next_start

    return chunks


if __name__ == "__main__":
    # Vérifier les textes courts, vides et les paramètres invalides.
    short = "Un texte court avec des accents : sécurité et données."
    assert len(chunk_text(short)) == 1
    assert chunk_text(short)[0]["text"] == short
    assert chunk_text("") == []
    assert chunk_text("   \n\t") == []
    for size, overlap in ((0, 0), (-1, 0), (500, -1), (500, 500), (500, 501)):
        try:
            chunk_text(short, size, overlap)
        except ValueError:
            pass
        else:
            raise AssertionError("Les paramètres invalides doivent être refusés.")
    try:
        chunk_text(None)
    except TypeError:
        pass
    else:
        raise AssertionError("Une entrée non textuelle doit être refusée.")

    # Vérifier les positions et le chevauchement sur un texte long.
    example = (
        "La protection des données personnelles concerne chaque organisme. "
        "Les personnes peuvent exercer leurs droits auprès du responsable.\n"
    ) * 10
    chunks = chunk_text(example)
    assert len(chunks) > 1
    for index, chunk in enumerate(chunks, start=1):
        assert chunk["chunk_id"] == index
        assert chunk["text"] == example[chunk["start_char"]:chunk["end_char"]]
        assert chunk["character_count"] == len(chunk["text"]) <= 500
    for previous, current in zip(chunks, chunks[1:]):
        shared = previous["end_char"] - current["start_char"]
        assert shared > 0
        assert previous["text"][-shared:] == current["text"][:shared]
    assert chunks[-1]["end_char"] == len(example.rstrip())

    print("Tests : réussis.")
    print(f"Nombre de chunks : {len(chunks)}")
    for chunk in chunks:
        print(f"\nChunk {chunk['chunk_id']}")
        print(f"Début : {chunk['start_char']}")
        print(f"Fin : {chunk['end_char']}")
        print(f"Caractères : {chunk['character_count']}")
        print(f"Aperçu : {chunk['text'][:80]}...")
