"""Embeddings locales con fastembed (ONNX, sin API ni claves).

El modelo se descarga la primera vez que se usa (unos 220 MB) y se guarda en caché.
"""

import re
from functools import lru_cache
from typing import Protocol

from ..config import settings

EMBEDDING_DIM = 384


class Embedder(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...


class FastEmbedder:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self._model = None

    def embed(self, texts: list[str]) -> list[list[float]]:
        if self._model is None:
            from fastembed import TextEmbedding  # import perezoso: es lento

            self._model = TextEmbedding(self.model_name)
        return [[float(x) for x in v] for v in self._model.embed(texts)]


@lru_cache(maxsize=1)
def get_embedder() -> Embedder:
    return FastEmbedder(settings.embedding_model)


def chunk_text(text: str, target: int = 450, max_len: int = 600) -> list[str]:
    """Trocea un texto en fragmentos de unos `target` caracteres sin partir frases.

    El modelo de embeddings por defecto solo lee unos 128 tokens (unos 500 caracteres),
    por eso los fragmentos son cortos.
    """
    pieces: list[str] = []
    for paragraph in re.split(r"\n\s*\n", text.strip()):
        paragraph = re.sub(r"\s+", " ", paragraph).strip()
        if not paragraph:
            continue
        if len(paragraph) <= max_len:
            pieces.append(paragraph)
            continue
        for sentence in re.split(r"(?<=[.!?;:])\s+", paragraph):
            while len(sentence) > max_len:  # frase enorme: se corta por palabras
                cut = sentence.rfind(" ", 0, max_len)
                cut = cut if cut > 0 else max_len
                pieces.append(sentence[:cut].strip())
                sentence = sentence[cut:].strip()
            if sentence:
                pieces.append(sentence)

    chunks: list[str] = []
    current = ""
    for piece in pieces:
        if current and len(current) + 1 + len(piece) > target:
            chunks.append(current)
            current = piece
        else:
            current = f"{current} {piece}".strip()
    if current:
        chunks.append(current)
    return chunks
