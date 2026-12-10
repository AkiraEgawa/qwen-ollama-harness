import json
import os
import subprocess
import sys
from pathlib import Path
from util.settings import get_installed_models, resolve_default_model
from util.memory import generate_session_id

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QComboBox,
)

HARNESS_DIR = Path(__file__).resolve().parent
SETTINGS_PATH = HARNESS_DIR / "util" / "settings.json"
SESSIONS_DIR = HARNESS_DIR / "data" / "sessions"
AGENT_SCRIPT = HARNESS_DIR / "agent.py"

DARK_STYLESHEET = """
QWidget {
    background-color: #121212;
    color: #E0E0E0;
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}
QGroupBox {
    border: 1px solid #2C2C2C;
    border-radius: 6px;
    margin-top: 10px;
    padding: 12px;
    font-weight: bold;
    color: #BBBBBB;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
}
QLineEdit {
    background-color: #1E1E1E;
    border: 1px solid #333333;
    border-radius: 4px;
    padding: 6px 8px;
    color: #FFFFFF;
}
QLineEdit:focus {
    border: 1px solid #4A9EFF;
}
QPushButton {
    background-color: #262626;
    border: 1px solid #3A3A3A;
    border-radius: 4px;
    padding: 6px 14px;
    color: #E0E0E0;
}
QPushButton:hover {
    background-color: #323232;
}
QPushButton#StartBtn {
    background-color: #1F6FEB;
    border: 1px solid #388BFD;
    color: #FFFFFF;
    font-weight: bold;
    font-size: 14px;
    padding: 10px;
}
QPushButton#StartBtn:hover {
    background-color: #388BFD;
}
"""


class AgentLauncher(QWidget):
    def __init__(self):
        super().__init__()
        self.launch_config = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Agent Manager")
        self.setMinimumWidth(520)

        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(12)

        # Choose a model
        model_group = QGroupBox("Ollama Model")
        model_layout = QHBoxLayout(model_group)

        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)  # Lets users pick from dropdown OR type any Ollama tag
        self.model_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.model_combo.lineEdit().setPlaceholderText(
            "No models found — type a tag to pull (e.g. qwen2.5-coder:7b)"
        )

        refresh_models_btn = QPushButton("Refresh")
        refresh_models_btn.clicked.connect(self.refresh_models)

        model_layout.addWidget(self.model_combo, stretch=1)
        model_layout.addWidget(refresh_models_btn)
        main_layout.addWidget(model_group)

        self.refresh_models()

        # --- Workspace Root Section ---
        workspace_group = QGroupBox("Workspace Root")
        workspace_layout = QHBoxLayout(workspace_group)

        self.folder_input = QLineEdit()
        self.folder_input.setPlaceholderText("Select project directory to sandbox agent...")
        self.folder_input.setText(str(Path.cwd()))

        browse_folder_btn = QPushButton("Browse...")
        browse_folder_btn.clicked.connect(self.select_folder)

        workspace_layout.addWidget(self.folder_input)
        workspace_layout.addWidget(browse_folder_btn)
        main_layout.addWidget(workspace_group)

        # --- Session Section ---
        session_group = QGroupBox("Session (Resume Existing or Create New)")
        session_layout = QVBoxLayout(session_group)

        # Row 1: Existing .jsonl file
        existing_row = QHBoxLayout()
        self.file_input = QLineEdit()
        self.file_input.setPlaceholderText("Resume existing .jsonl session file...")
        self.file_input.textChanged.connect(self._on_file_typed)

        browse_file_btn = QPushButton("Select File...")
        browse_file_btn.clicked.connect(self.select_file)

        existing_row.addWidget(self.file_input)
        existing_row.addWidget(browse_file_btn)
        session_layout.addLayout(existing_row)

        or_label = QLabel("— OR —")
        or_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        or_label.setStyleSheet("color: #777777; font-size: 11px;")
        session_layout.addWidget(or_label)

        # Row 2: New/named session
        self.session_input = QLineEdit()
        self.session_input.setPlaceholderText("Enter session name (leave blank to auto-generate timestamped ID)...")
        self.session_input.textChanged.connect(self._on_name_typed)
        session_layout.addWidget(self.session_input)

        main_layout.addWidget(session_group)

        # --- Actions Footer ---
        footer_layout = QHBoxLayout()

        settings_btn = QPushButton("Edit Settings")
        settings_btn.clicked.connect(self.open_settings)

        self.start_btn = QPushButton("Start Agent")
        self.start_btn.setObjectName("StartBtn")
        self.start_btn.clicked.connect(self.start_agent)

        footer_layout.addWidget(settings_btn)
        footer_layout.addWidget(self.start_btn, stretch=1)
        main_layout.addLayout(footer_layout)

    def _on_file_typed(self, text: str):
        if text.strip() and self.session_input.text():
            self.session_input.blockSignals(True)
            self.session_input.clear()
            self.session_input.blockSignals(False)

    def _on_name_typed(self, text: str):
        if text.strip() and self.file_input.text():
            self.file_input.blockSignals(True)
            self.file_input.clear()
            self.file_input.blockSignals(False)

    def select_folder(self):
        folder_path = QFileDialog.getExistingDirectory(
            self, "Select Project Root Folder", self.folder_input.text() or str(Path.cwd())
        )
        if folder_path:
            self.folder_input.setText(folder_path)

    def select_file(self):
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Session File",
            str(SESSIONS_DIR),
            "JSONL Files (*.jsonl);;All Files (*)",
        )
        if file_path:
            self.file_input.setText(file_path)

    def open_settings(self):
        SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        if not SETTINGS_PATH.exists():
            SETTINGS_PATH.write_text(
                json.dumps(
                    {
                        "model": "qwen2.5-coder:7b",
                        "options": {
                            "temperature": 0.4,
                            "num_ctx": 8192,
                            "num_predict": 4096,
                            "repeat_penalty": 1.06,
                        },
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
        try:
            if os.name == "nt":
                os.startfile(SETTINGS_PATH)
            else:
                subprocess.Popen(["xdg-open", str(SETTINGS_PATH)])
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not open settings file:\n{e}")

    def refresh_models(self):
        current_text = self.model_combo.currentText().strip()
        installed = get_installed_models()

        self.model_combo.blockSignals(True)
        self.model_combo.clear()

        if installed:
            self.model_combo.addItems(installed)
            # Restore previous selection or default to saved model in settings.json
            if current_text in installed:
                self.model_combo.setCurrentText(current_text)
            elif SETTINGS_PATH.exists():
                saved_model = json.loads(SETTINGS_PATH.read_text(encoding="utf-8")).get("model", "")
                if saved_model in installed:
                    self.model_combo.setCurrentText(saved_model)
            chosen = resolve_default_model(installed, SETTINGS_PATH, current_text=current_text)
            if chosen:
                self.model_combo.setCurrentText(chosen)
        else:
            # Leave currentText empty so lineEdit().placeholderText() displays cleanly
            self.model_combo.setCurrentIndex(-1)
            self.model_combo.clearEditText()
        self.model_combo.blockSignals(False)

    def start_agent(self):
        root_str = self.folder_input.text().strip()
        if not root_str:
            QMessageBox.warning(self, "Missing Workspace", "Please select a project root folder.")
            return

        root_path = Path(root_str).expanduser().resolve()
        if not root_path.is_dir():
            QMessageBox.critical(self, "Invalid Directory", f"Workspace folder does not exist:\n{root_path}")
            return

        # 1. Load settings.json
        try:
            with SETTINGS_PATH.open("r", encoding="utf-8") as f:
                settings = json.load(f)
        except Exception as e:
            QMessageBox.critical(self, "Settings Error", f"Could not load {SETTINGS_PATH}:\n{e}")
            return

        # 2. Resolve session file (existing file vs. named session)
        selected_file = self.file_input.text().strip()
        session_name = self.session_input.text().strip()

        if selected_file:
            session_path = Path(selected_file).resolve()
            if not session_path.is_file():
                QMessageBox.critical(self, "Missing File", f"Selected session file does not exist:\n{session_path}")
                return
        elif session_name:
            clean_name = session_name[:-6] if session_name.endswith(".jsonl") else session_name
            SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
            session_path = SESSIONS_DIR / f"{clean_name}.jsonl"

            try:
                with session_path.open("r", encoding="utf-8"):
                    pass
            except FileNotFoundError:
                session_path.touch()
                with session_path.open("r", encoding="utf-8"):
                    pass
        else:
            clean_name = (
                session_name[:-6] if session_name.endswith(".jsonl") else session_name
            ) or generate_session_id()
            SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
            session_path = SESSIONS_DIR / f"{clean_name}.jsonl"
            session_path.touch(exist_ok=True)

        result = {
            "root": str(root_path),
            "settings": settings,
            "session": session_path.name,
        }

        self.launch_config = result
        print(json.dumps(result, indent=4))

        # 3. Launch agent.py with -r <root> and -l <session>
        if not AGENT_SCRIPT.is_file():
            QMessageBox.critical(self, "Error", f"Could not find agent script at:\n{AGENT_SCRIPT}")
            return

        selected_model = self.model_combo.currentText().strip()

        if not selected_model:
            QMessageBox.warning(
                self,
                "No Model Selected",
                "No local Ollama models were detected and no model tag was entered.\n"
                "Pull a model with 'ollama pull <model>' or type a model tag to download.",
            )
            return
        
        settings["model"] = selected_model

        # Save chosen model back to settings.json so CLI runs also remember it
        with SETTINGS_PATH.open("w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)

        cmd = [
            sys.executable,
            str(AGENT_SCRIPT),
            "-r",
            str(root_path),
            "-l",
            session_path.name,
            "-m",
            selected_model,
        ]

        try:
            creation_flags = subprocess.CREATE_NEW_CONSOLE if os.name == "nt" else 0
            subprocess.Popen(cmd, cwd=str(HARNESS_DIR), creationflags=creation_flags)
            self.close()
        except Exception as e:
            QMessageBox.critical(self, "Launch Error", f"Failed to start agent:\n{e}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_STYLESHEET)
    window = AgentLauncher()
    window.show()
    sys.exit(app.exec())