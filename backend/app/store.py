import hashlib, json, os
from pathlib import Path
from typing import Dict

META_DIR = Path(os.getenv("META_DIR", "./.meta"))
META_DIR.mkdir(parents=True, exist_ok=True)
HASH_FILE = META_DIR / "hashes.json"

def md5(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()

def load_hashes() -> Dict[str, str]:
    if HASH_FILE.exists():
        return json.loads(HASH_FILE.read_text())
    return {}

def save_hashes(h: Dict[str, str]) -> None:
    HASH_FILE.write_text(json.dumps(h, indent=2))
