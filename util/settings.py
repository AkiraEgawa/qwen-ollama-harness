import requests

OLLAMA_BASE_URL = "http://localhost:11434"

def get_installed_models() -> list[str]:
    """Fetches all locally installed model tags from Ollama."""
    try:
        res = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=2)
        res.raise_for_status()
        models = res.json().get("models", [])
        return [m["name"] for m in models if "name" in m]
    except Exception:
        return []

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