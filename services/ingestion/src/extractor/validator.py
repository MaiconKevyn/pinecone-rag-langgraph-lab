from shared.models.extraction import PayrollField

_CONFIDENCE_PENALTY = 0.4  # max confidence when value not found literally in raw text


def _value_representations(value: float) -> list[str]:
    """Returns multiple string formats of a float to match Brazilian and international notation."""
    plain = f"{value:.2f}"                                         # 3842.17
    br = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")  # 3.842,17
    intl = f"{value:,.2f}"                                         # 3,842.17
    no_cents = str(int(value))                                     # 3842
    return [plain, br, intl, no_cents]


def validate_against_raw_text(fields: list[PayrollField], raw_text: str) -> list[PayrollField]:
    """
    Cross-checks each field's numeric value against the raw document text.
    Reduces confidence for values not literally present — guards against LLM hallucination.
    """
    validated = []
    for field in fields:
        representations = _value_representations(field.value)
        found = any(rep in raw_text for rep in representations)
        if not found:
            field = field.model_copy(update={"confidence": min(field.confidence, _CONFIDENCE_PENALTY)})
        validated.append(field)
    return validated
