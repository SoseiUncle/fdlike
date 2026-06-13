"""Lightweight text viewer / editor dialog used for F3 (view) and F4 (edit)."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)


class TextDialog(QDialog):
    def __init__(self, path: str, read_only: bool, parent=None) -> None:
        super().__init__(parent)
        self.path = path
        self.setWindowTitle(f"{'View' if read_only else 'Edit'} - {path}")
        self.resize(800, 600)

        self.editor = QPlainTextEdit()
        self.editor.setReadOnly(read_only)

        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                self.editor.setPlainText(fh.read())
        except OSError as exc:
            QMessageBox.critical(self, "Error", f"Failed to open file:\n{exc}")
            self.editor.setPlainText("")
            self.editor.setReadOnly(True)

        layout = QVBoxLayout(self)
        layout.addWidget(self.editor)

        if not read_only:
            save_button = QPushButton("Save (Ctrl+S)")
            save_button.clicked.connect(self.save)
            save_button.setShortcut("Ctrl+S")
            layout.addWidget(save_button)

    def save(self) -> None:
        try:
            with open(self.path, "w", encoding="utf-8") as fh:
                fh.write(self.editor.toPlainText())
        except OSError as exc:
            QMessageBox.critical(self, "Error", f"Failed to save file:\n{exc}")
