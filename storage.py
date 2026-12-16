import json
from pathlib import Path


def save_json(data, path):
    """Guarda datos de Python como JSON legible y devuelve la ruta como texto."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    output_path.write_text(text, encoding="utf-8")
    return str(output_path)


def load_json(path):
    """Lee un archivo JSON y devuelve los datos como objetos de Python."""
    input_path = Path(path)
    text = input_path.read_text(encoding="utf-8")
    return json.loads(text)
