# **Qwen Ollama Harness**

## **Project Overview & Description**
**Qwen Ollama Harness** is a lightweight, local-first execution harness that turns locally hosted Ollama models (such as `qwen2.5-coder:7b`) into autonomous developer agents capable of inspecting, writing, and testing code inside a sandboxed workspace.

Instead of relying on cloud APIs or heavy agent frameworks, this harness wraps a standard local chat model in a structured tool-use loop with crash-proof persistence and strict filesystem guardrails:
- **Path-Sandboxed Workspace Tools:** Gives the model controlled access to read files, write code, create folders, and run shell commands—strictly locked to the selected project root directory to prevent path traversal or unintended system edits.
- **Fault-Tolerant JSON Loop:** Enforces single-step structured JSON actions via `AGENT.md` system instructions and automatically recovers malformed model responses using `json-repair`.
- **Crash-Proof Session Resumption:** Streams every prompt, tool call, and output to `data/sessions/<session>.jsonl` as an append-only log, allowing you to pause, inspect, or resume any session via CLI or GUI.
- **Persistent Markdown Memory:** Injects user rules and environment notes from `data/MEMORY.md` across sessions without bloating the active context window.
- **PyQt6 Desktop Launcher:** Provides a dark-mode GUI (`main.py`) to configure workspace roots, resume or create `.jsonl` sessions, and tweak model parameters.

## **Prerequisites**
To run this project, you need:
- **Ollama** installed and running locally (`http://localhost:11434`) with a pulled model (default: `qwen2.5-coder:7b`)
- **Python 3.10 or higher**
- **Required Libraries**
  - `requests` (`>= 2.32.0`): Communicates with the local Ollama REST API (`/api/chat`).
  - `json-repair` (`>= 0.64.0`): Repairs malformed or truncated JSON outputs from local models so the execution loop stays resilient.
  - `PyQt6` (`>= 6.7.0`): Powers the desktop launcher GUI.
  - **Python Standard Library:** Uses `argparse`, `datetime`, `json`, `os`, `pathlib`, `re`, `shlex`, `shutil`, `subprocess`, `sys`, `typing`, `uuid`, and `warnings` (all built into Python).

[IMPORTANT] **External Library Installation** Verify your Python version, install dependencies from `requirements.txt`, and make sure Ollama is running locally with at least one model pulled (e.g., `qwen2.5-coder:7b` is recommended for coding tasks, though any local Ollama model works):
```bash
python --version
pip install -r requirements.txt
ollama list # Checks your pre-installed models
# Optional: ollama pull qwen2.5-coder:7b
```

## Running
### **Step 1: Run Main.py**
Open your terminal, navigate to the project folder, and run:
```bash
python main.py
```

**CLI Alternative**: You can skip the GUi and launc the agent directly from your terminal
```bash
python agent.py --root <root_directory> --load <session_file> --model <model_name>
```
The arguments `--root` (`-r`), `--load` (`-l`), and `--model` (`-m`) are all optional—omitting them defaults the workspace to the current directory and generates a fresh timestamped session ID, with the model defaulting to qwen2.5-coder:7b.

### **Step 2: Configure your Settings**
1. Click **Browse...** under **Workspace Root** to select the project directory the agent is allowed to operate in
2. To continue an existing session, click **Select File...** and pick a `.jsonl` transcript from `data/sessions/`.
3. To start a new named session, enter a name in the session input field (or leave both blank to auto-generate a unique timestamped session ID).

### **Step 3: Edit Model Settings (In Progress)**
Click **Edit Settings** in the launcher to open `util/settings.json` and adjust Ollama inference parameters (`temperature`, `num_ctx`, `num_predict`, `repeat_penalty`). Full integration of all settings fields is still being finalized.

# Inspiration
This project was inspired by a curiosity of how agents worked. Specifically, how system prompting, structured tool schemas, context budgeting, and memory persistence turn a stateless text generative into an iterative problem solver.
Additionally, with growing privacy and cybersecurity concerns about sending proprietary codebases and credentials to third-party cloud APIs, this harness is designed to run locally with strict directory sandboxing so your code never leaves your machine.

# **AI Disclosure**
This project was made with the help of Gemini on research and coding.
The frontend was almost entirely AI, but logic was made personally.
