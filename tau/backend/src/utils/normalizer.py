def normalize_generation(generation: str | list[str | dict[str, str]]) -> str:
    """
    Accepts:
      - a string (OpenAI style)
      - a list of dicts with 'text' (Anthropic style)
      - a list of strings
    Returns:
      - a single string
    """
    if isinstance(generation, str):
        return generation
    elif isinstance(generation, list):
        # List of dicts with 'text'
        if all(isinstance(item, dict) and 'text' in item for item in generation):
            return " ".join(item['text'] for item in generation)
        # List of strings
        elif all(isinstance(item, str) for item in generation):
            return " ".join(generation)
        else:
            raise ValueError("List must contain either all dicts with 'text' or all strings.")
