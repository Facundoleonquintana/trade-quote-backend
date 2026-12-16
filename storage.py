import json
from pathlib import Path


def save_json(data, path):
    """Guarda datos de Python como JSON legible y devuelve la ruta como texto."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    output_path.write_text(text, encoding="utf-8")
    return str(output_path)
