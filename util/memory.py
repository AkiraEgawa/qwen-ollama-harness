from pathlib import Path
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any
import uuid
import warnings

HARNESS_DIR = Path(__file__).resolve().parent.parent
SETTINGS_PATH = HARNESS_DIR / "util" / "settings.json"
AGENT_MD_PATH = HARNESS_DIR / "AGENT.md"
DATA_DIR = HARNESS_DIR / "data"
MEMORY_FILE = DATA_DIR / "MEMORY.md"
SESSIONS_DIR = DATA_DIR / "sessions"


def load_memory(max_lines: int = 50) -> str:
    if not MEMORY_FILE.exists():
        return ""
    lines = MEMORY_FILE.read_text(encoding="utf-8").splitlines()
    return "\n".join(lines[:max_lines]).strip()


def build_system_prompt(tool_schemas: list[dict], memory_text: str = "") -> str:
    template = AGENT_MD_PATH.read_text(encoding="utf-8")
    memory_block = memory_text.strip() if memory_text.strip() else "No persistent notes recorded yet."
    return (
        template
        .replace("{{TOOL_SCHEMAS}}", json.dumps(tool_schemas, indent=2))
        .replace("{{MEMORY}}", memory_block)
    )

def append_action(step: dict[str, Any] | str, result: Any, session_id: int | str) -> bool:
    """
    Appends a single step/result pair to sessions/{session_id}.jsonl.
    Creates the sessions/ directory and .jsonl file automatically if missing.
    """
    try:
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        session_file = SESSIONS_DIR / f"{session_id}.jsonl"

        # Parse step if a raw JSON string was passed in instead of a dict
        parsed_step = json.loads(step) if isinstance(step, str) else step

        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "step": parsed_step,
            "result": result,
        }

        with session_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

        return True

    except Exception as e:
        warnings.warn(
            f"[memory.py] Failed to append action to sessions/{session_id}.jsonl: {e}",
            RuntimeWarning,
            stacklevel=2,
        )
        return False

def generate_session_id() -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    short_hash = uuid.uuid4().hex[:6]
    return f"{timestamp}_{short_hash}"  # e.g., "20261126_121805_a4f91c"

def load_session(session_id: str) -> list[dict]:
    """Rebuilds the Ollama messages array from a saved .jsonl transcript."""
    session_file = SESSIONS_DIR / f"{session_id}.jsonl"
    if not session_file.exists():
        return []

    reconstructed = []
    with session_file.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue  # Skip empty lines (e.g., freshly touched files)

            try:
                entry = json.loads(line)
                step = entry["step"]
                result = entry["result"]
            except (json.JSONDecodeError, KeyError) as e:
                warnings.warn(f"[memory.py] Skipping malformed line {line_no} in {session_file.name}: {e}")
                continue

            if step.get("action") == "user_prompt":
                reconstructed.append({"role": "user", "content": f"User Goal: {result}"})
            elif step.get("action") == "final_answer":
                reconstructed.append({"role": "assistant", "content": json.dumps(step)})
            else:
                reconstructed.append({"role": "assistant", "content": json.dumps(step)})
                reconstructed.append({
                    "role": "user",
                    "content": (
                        f"<tool_execution name=\"{step.get('action')}\">\n"
                        f"<output>\n{result}\n</output>\n"
                        f"</tool_execution>"
                    ),
                })
    return reconstructed