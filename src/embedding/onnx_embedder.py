import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
from huggingface_hub import snapshot_download


class OnnxEmbedder:
    """Génère des embeddings normalisés avec le modèle ONNX local sur CPU."""

    def __init__(self, model_name="sentence-transformers/all-MiniLM-L6-v2"):
        self.model_name = model_name
        try:
            # Empêcher Transformers de charger les bibliothèques interdites.
            # Ces entrées bloquent aussi leurs imports indirects dans le processus.
            for name in ("torch", "sentence_transformers"):
                if sys.modules.get(name) is not None:
                    raise RuntimeError(f"La bibliothèque {name} est déjà importée.")
                sys.modules[name] = None
            from transformers import AutoTokenizer

            # Utiliser uniquement les fichiers déjà téléchargés dans le cache.
            local_path = Path(snapshot_download(
                model_name,
                local_files_only=True,
                allow_patterns=[
                    "onnx/model.onnx", "onnx/model.onnx_data", "config.json",
                    "tokenizer.json", "tokenizer_config.json",
                    "special_tokens_map.json", "vocab.txt", "added_tokens.json",
                ],
            ))
            self.tokenizer = AutoTokenizer.from_pretrained(
                str(local_path), local_files_only=True,
            )
            self.session = ort.InferenceSession(
                str(local_path / "onnx" / "model.onnx"),
                providers=["CPUExecutionProvider"],
            )
            if self.session.get_providers() != ["CPUExecutionProvider"]:
                raise RuntimeError("Le modèle doit utiliser uniquement le CPU.")
        except Exception as error:
            raise RuntimeError(
                f"Impossible de charger le modèle ONNX local {model_name}: {error}"
            ) from error

    def embed_text(self, text):
        """Retourne un vecteur NumPy de 384 dimensions pour un texte non vide."""
        if not isinstance(text, str):
            raise TypeError("Le texte doit être une chaîne de caractères.")
        if not text.strip():
            raise ValueError("Le texte ne doit pas être vide.")

        try:
            tokens = self.tokenizer(
                text, return_tensors="np", truncation=True, max_length=256,
            )

            # Fournir uniquement les entrées déclarées par le modèle ONNX.
            inputs = {}
            for item in self.session.get_inputs():
                if item.name not in {"input_ids", "attention_mask", "token_type_ids"}:
                    raise ValueError(f"Entrée ONNX non prise en charge: {item.name}")
                value = tokens.get(item.name)
                if value is None and item.name == "token_type_ids":
                    value = np.zeros_like(tokens["input_ids"])
                if value is None:
                    raise ValueError(f"Entrée ONNX manquante: {item.name}")
                dtype = {"tensor(int64)": np.int64, "tensor(int32)": np.int32}[item.type]
                inputs[item.name] = np.asarray(value, dtype=dtype)

            outputs = self.session.run(None, inputs)
            token_embeddings = next(
                output for output in outputs
                if output.ndim == 3 and output.shape[-1] == 384
            )

            # Calculer la moyenne des tokens en excluant le padding.
            mask = tokens["attention_mask"][..., None].astype(token_embeddings.dtype)
            pooled = (token_embeddings * mask).sum(axis=1) / np.maximum(
                mask.sum(axis=1), 1e-9,
            )
            vector = pooled[0]
            norm = np.linalg.norm(vector)
            if vector.shape != (384,) or not np.isfinite(vector).all() or norm <= 0:
                raise ValueError("Le modèle a produit un vecteur invalide.")

            # Normaliser le vecteur pour obtenir une norme L2 égale à 1.
            return vector / norm
        except Exception as error:
            raise RuntimeError(f"Erreur d'inférence ONNX: {error}") from error

    def embed_texts(self, texts):
        """Retourne une liste de vecteurs, dans l'ordre des textes fournis."""
        if not isinstance(texts, list):
            raise TypeError("texts doit être une liste de chaînes de caractères.")
        # Vérifier toute la liste avant de commencer les inférences.
        for index, text in enumerate(texts):
            if not isinstance(text, str):
                raise TypeError(f"Le texte à l'indice {index} doit être une chaîne.")
            if not text.strip():
                raise ValueError(f"Le texte à l'indice {index} ne doit pas être vide.")
        return [self.embed_text(text) for text in texts]


if __name__ == "__main__":
    # Tester uniquement une phrase et une petite liste de deux textes.
    embedder = OnnxEmbedder()
    embedding = embedder.embed_text("Le RGPD protège les données personnelles.")
    embeddings = embedder.embed_texts([
        "Le RGPD protège les données personnelles.",
        "La CNIL accompagne les organismes dans la protection des données.",
    ])
    print(f"Modèle : {embedder.model_name}")
    print(f"Provider : {embedder.session.get_providers()[0]}")
    print(f"Dimension du premier embedding : {embedding.size}")
    print(f"Norme L2 : {float(np.linalg.norm(embedding))}")
    print(f"Nombre d'embeddings générés pour la liste : {len(embeddings)}")
    print(f"10 premières valeurs : {embedding[:10].tolist()}")
