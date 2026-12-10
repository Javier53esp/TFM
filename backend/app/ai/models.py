"""Lista los modelos a los que da acceso tu clave: python -m app.ai.models"""

import anthropic

from ..config import settings
from .llm import get_client


def main() -> None:
    print(f"Modelo configurado (LLM_MODEL): {settings.llm_model_name}")
    try:
        ids = [m.id for m in get_client().models.list(limit=100)]
    except anthropic.APIError as exc:
        print(f"Error: {exc.__class__.__name__}: {getattr(exc, 'message', exc)}")
        return
    print("Modelos disponibles con tu clave:")
    for model_id in ids:
        print(f"  {model_id}")


if __name__ == "__main__":
    main()
