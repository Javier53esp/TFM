"""Llamada común a la API de Anthropic con salida estructurada y errores claros."""

import anthropic

from ..config import settings


class LLMError(Exception):
    """Fallo al usar la IA (mensaje apto para el usuario)."""


def get_client() -> anthropic.Anthropic:
    """Cliente real. Usa LLM_API_KEY del .env o, si no, ANTHROPIC_API_KEY del entorno."""
    return anthropic.Anthropic(api_key=settings.llm_api_key or None)


def get_llm_client():
    """Dependencia de FastAPI que entrega el cliente de la IA (los tests la sustituyen)."""
    return get_client()


def parse_structured(client, system: str, user: str, output_format, max_tokens: int = 16000):
    """Una llamada con salida estructurada; devuelve el objeto validado."""
    try:
        response = client.messages.parse(
            model=settings.llm_model_name,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_format=output_format,
        )
    except anthropic.AuthenticationError as exc:
        raise LLMError("La clave de la API de Anthropic no es válida.") from exc
    except anthropic.APIError as exc:
        raise LLMError(f"Error al llamar a la API de Anthropic: {exc.__class__.__name__}.") from exc

    if response.stop_reason == "refusal":
        raise LLMError("El modelo ha rechazado analizar este documento.")
    if response.stop_reason == "max_tokens" or response.parsed_output is None:
        raise LLMError("La respuesta del modelo está incompleta; prueba con un documento más corto.")
    return response.parsed_output
