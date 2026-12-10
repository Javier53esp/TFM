# data/evaluacion

Referencias hechas **por una persona** para medir la calidad de la IA. Solo pliegos públicos y datos ficticios: nada confidencial.

## Formato de una referencia (JSON)

```json
{
  "pliego": "04_pliego_breve_software_gestion.pdf",
  "corpus": "../demo/empresa",
  "revisado": true,
  "requisitos": [
    {
      "codigo": "RT-01",
      "texto": "El licitador aportará la certificación ISO 27001.",
      "cita": "copia literal del pliego",
      "categoria": "tecnico",
      "obligatorio": true,
      "contraste": "cumple",
      "evidencia_en": ["05_certificaciones.md"]
    }
  ]
}
```

- `pliego`: archivo (se busca junto a la referencia y en `data/demo/pliegos`).
- `corpus`: carpeta con los documentos de la empresa, relativa a la referencia.
- `categoria`, `obligatorio`, `contraste` (`cumple`, `parcial` o `brecha`) y `evidencia_en` son opcionales. Sin `contraste`, el requisito cuenta para la extracción pero no para el contraste. Los datos del contrato (`informativo`) no llevan `contraste`.
- `revisado`: ponlo a `true` solo cuando una persona haya revisado el archivo entero.

## Cómo se crea y se usa

Desde `backend`, con el entorno activado y la clave de la API en `.env`:

```powershell
# 1. Borrador (lo genera la IA; hay que corregirlo a mano)
python -m app.ai.evaluate plantilla ..\data\demo\pliegos\04_pliego_breve_software_gestion.pdf -o ..\data\evaluacion\04_referencia.json
# 2. Mide (3 repeticiones; guarda informe.md e informe.json)
python -m app.ai.evaluate medir ..\data\evaluacion\04_referencia.json --repeticiones 3 --salida ..\data\evaluacion\informe_04.md
# Para comparar modelos
python -m app.ai.evaluate medir ..\data\evaluacion\04_referencia.json --modelo claude-opus-5-5
```

**Ojo con el sesgo:** si partes del borrador de la IA, tiende a darle la razón. Lee el pliego primero, marca tus requisitos y solo después compara con el borrador para ver qué se te escapó.

Las pruebas automáticas de esta herramienta (`tests/backend/test_evaluate.py`) usan una IA simulada: no demuestran la calidad de la IA real, solo que las cifras se calculan bien.
