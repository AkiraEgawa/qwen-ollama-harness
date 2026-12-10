import json
from pathlib import Path
import requests

OLLAMA_BASE_URL = "http://localhost:11434"

def get_installed_models() -> list[str]:
    """Fetches all locally installed model tags from Ollama (/api/tags)."""
    try:
        res = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=2)
        res.raise_for_status()
        models = res.json().get("models", [])
        return [m["name"] for m in models if isinstance(m, dict) and "name" in m]
    except requests.RequestException:
        return []

def resolve_default_model(installed: list[str], settings_path: Path, current_text: str = "") -> str | None:
    """
    Applies the fallback priority to pick the initial model:
      0. Keep the user's current selection if they already picked/typed an installed model
      1. Saved 'model' in util/settings.json (if still installed)
      2. 'qwen2.5-coder:7b' (only if installed)
      3. First installed model (installed[0])
      4. None if no models are installed (triggers empty placeholder text)
    """
    if not installed:
        return None

    def _match_installed(candidate: str) -> str | None:
        if not candidate:
            return None
        if candidate in installed:
            return candidate
        # Ollama defaults untagged model names to ':latest'
        if ":" not in candidate and f"{candidate}:latest" in installed:
            return f"{candidate}:latest"
        return None

    # 0. Preserve current selection across manual "Refresh" clicks
    if matched := _match_installed(current_text.strip()):
        return matched

    # 1. Check saved model in util/settings.json
    if settings_path.exists():
        try:
            data = json.loads(settings_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                if matched := _match_installed(str(data.get("model", "")).strip()):
                    return matched
        except Exception:
            pass

    # 2. Check 'qwen2.5-coder:7b' if present
    if matched := _match_installed("qwen2.5-coder:7b"):
        return matched

    # 3. Fallback to whatever model they have installed first
    return installed[0]

def check_model_status(target_model: str) -> dict:
    """
    Checks Ollama server status, local model availability, and active memory load.
    Handles ':latest' tag normalization automatically.
    """
    normalized = target_model if ":" in target_model else f"{target_model}:latest"

    try:
        # 1. Check installed models on disk (/api/tags)
        tags_res = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=2)
        tags_res.raise_for_status()
        installed = [m["name"] for m in tags_res.json().get("models", [])]

        is_installed = target_model in installed or normalized in installed

        # 2. Check models currently loaded in VRAM/RAM (/api/ps)
        ps_res = requests.get(f"{OLLAMA_BASE_URL}/api/ps", timeout=2)
        ps_res.raise_for_status()
        running = [m["name"] for m in ps_res.json().get("models", [])]

        is_running = target_model in running or normalized in running

        return {
            "ollama_online": True,
            "installed": is_installed,
            "running": is_running,
            "active_models": running,
        }
    except requests.RequestException as e:
        return {
            "ollama_online": False,
            "installed": False,
            "running": False,
            "active_models": [],
            "error": str(e),
        }