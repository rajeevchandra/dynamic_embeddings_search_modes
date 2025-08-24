import os, time, threading
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import requests
from dotenv import load_dotenv

load_dotenv()
API_BASE = os.getenv("API_BASE", "http://localhost:8000")
WATCH_DIR = Path("./watched_docs")
WATCH_DIR.mkdir(parents=True, exist_ok=True)

_pending = {}
DEBOUNCE_MS = 400
READ_RETRY_SECONDS = 8
API_TIMEOUT_SECONDS = 60

def _ignore(path: Path) -> bool:
    name = path.name.lower()
    if path.is_dir():
        return True
    if not name.endswith(('.txt', '.md', '.json')):
        return True
    if name.startswith('~$') or name.endswith('.tmp') or name.endswith('.swp'):
        return True
    if name == 'new text document.txt':
        return True
    return False

def _safe_read_text(path: Path) -> str | None:
    deadline = time.time() + READ_RETRY_SECONDS
    last_err = None
    while time.time() < deadline:
        try:
            return path.read_text(encoding='utf-8', errors='ignore')
        except Exception as e:
            last_err = e
            time.sleep(0.2)
    print(f"error: could not read {path} after retries: {last_err}")
    return None

def _post_json(url: str, payload: dict):
    try:
        r = requests.post(url, json=payload, timeout=API_TIMEOUT_SECONDS)
        try:
            data = r.json()
            print(f"[{r.status_code}] {data}")
        except ValueError:
            print(f"[{r.status_code}] {r.text[:400]}")
    except Exception as e:
        print("error:", repr(e))

def _process(path: Path, created: bool):
    if _ignore(path):
        return
    text = _safe_read_text(path)
    if text is None or text.strip() == '':
        return
    doc = {'id': path.stem, 'text': text, 'metadata': {'id': path.stem, 'source_path': str(path.resolve())}}
    if created:
        print(f"[watch] new file: {path.name}")
        _post_json(f"{API_BASE}/ingest", {'docs': [doc]})
    else:
        print(f"[watch] change detected: {path.name}")
        _post_json(f"{API_BASE}/update", {'docs': [doc]})

def _debounced(path: Path, created: bool):
    t = _pending.get(path)
    if t and t.is_alive():
        t.cancel()
    timer = threading.Timer(DEBOUNCE_MS / 1000.0, _process, args=(path, created))
    _pending[path] = timer
    timer.start()

class Handler(FileSystemEventHandler):
    def on_created(self, event):
        p = Path(event.src_path)
        if _ignore(p): return
        _debounced(p, created=True)

    def on_modified(self, event):
        p = Path(event.src_path)
        if _ignore(p): return
        _debounced(p, created=False)

if __name__ == '__main__':
    print(f"Watching {WATCH_DIR.resolve()} ...")
    obs = Observer()
    obs.schedule(Handler(), str(WATCH_DIR), recursive=False)
    obs.start()
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        obs.stop()
    obs.join()
