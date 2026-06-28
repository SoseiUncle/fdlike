"""Lightweight text viewer / editor dialog used for F3 (view) and F4 (edit)."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)


# Tried in order when opening a text file; covers UTF-8 (with/without BOM)
# and Shift-JIS, the common encoding for legacy Japanese text files on Windows.
CANDIDATE_ENCODINGS = ("utf-8-sig", "cp932")


class TextDialog(QDialog):
    def __init__(self, path: str, read_only: bool, parent=None) -> None:
        super().__init__(parent)
        self.path = path
        self.encoding = "utf-8"
        self.setWindowTitle(f"{'View' if read_only else 'Edit'} - {path}")
        self.resize(800, 600)

        self.editor = QPlainTextEdit()
        self.editor.setReadOnly(read_only)

        try:
            self.editor.setPlainText(self._read_text(path))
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

    def _read_text(self, path: str) -> str:
        with open(path, "rb") as fh:
            raw = fh.read()
        for encoding in CANDIDATE_ENCODINGS:
            try:
                text = raw.decode(encoding)
            except UnicodeDecodeError:
                continue
            self.encoding = encoding
            return text
        self.encoding = "utf-8"
        return raw.decode("utf-8", errors="replace")

    def save(self) -> None:
        try:
            with open(self.path, "w", encoding=self.encoding) as fh:
                fh.write(self.editor.toPlainText())
        except OSError as exc:
            QMessageBox.critical(self, "Error", f"Failed to save file:\n{exc}")
