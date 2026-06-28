"""Main window: a two-pane file manager with FD-style function-key shortcuts."""
from __future__ import annotations

import os
import shutil

from PySide6.QtCore import QUrl, Qt
from PySide6.QtGui import QDesktopServices, QShortcut
from PySide6.QtWidgets import (
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QWidget,
)

from .file_pane import FilePane
from .text_dialog import TextDialog

FUNCTION_KEY_LABELS = [
    ("F2", "Rename"),
    ("F3", "View"),
    ("F4", "Edit"),
    ("F5", "Copy"),
    ("F6", "Move"),
    ("F7", "Mkdir"),
    ("F8", "Delete"),
    ("F10", "Quit"),
]


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("fdlike")
        self.resize(1400, 800)

        home = os.path.expanduser("~")
        self.left_pane = FilePane(home)
        self.right_pane = FilePane(home)

        for pane in (self.left_pane, self.right_pane):
            pane.activated_path.connect(self._open_with_default_app)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self.left_pane)
        splitter.addWidget(self.right_pane)
        splitter.setSizes([700, 700])

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(splitter)
        self.setCentralWidget(central)

        self._active_pane = self.left_pane
        for pane in (self.left_pane, self.right_pane):
            pane.view.installEventFilter(self)
            pane.path_edit.installEventFilter(self)

        self._build_status_bar()
        self._setup_shortcuts()

    # ------------------------------------------------------------------
    # Active pane tracking
    # ------------------------------------------------------------------
    def eventFilter(self, obj, event):
        if event.type() == event.Type.FocusIn:
            if obj in (self.left_pane.view, self.left_pane.path_edit):
                self._active_pane = self.left_pane
            elif obj in (self.right_pane.view, self.right_pane.path_edit):
                self._active_pane = self.right_pane
        return super().eventFilter(obj, event)

    def _other_pane(self) -> FilePane:
        return self.right_pane if self._active_pane is self.left_pane else self.left_pane

    # ------------------------------------------------------------------
    # UI helpers
    # ------------------------------------------------------------------
    def _build_status_bar(self) -> None:
        bar = self.statusBar()
        text = "  ".join(f"{key}:{label}" for key, label in FUNCTION_KEY_LABELS)
        text += "   Tab:Switch pane   Ctrl+L:Go to path   Backspace:Up   Enter:Open"
        bar.addWidget(QLabel(text))

    def _setup_shortcuts(self) -> None:
        bindings = {
            "Tab": self.switch_pane,
            "Backspace": self.go_up,
            "F2": self.rename_selected,
            "F3": self.view_selected,
            "F4": self.edit_selected,
            "F5": self.copy_selected,
            "F6": self.move_selected,
            "F7": self.make_directory,
            "F8": self.delete_selected,
            "Delete": self.delete_selected,
            "F10": self.close,
            "Ctrl+R": self.refresh_panes,
            "Ctrl+Q": self.close,
            "Ctrl+L": self.focus_active_path,
        }
        for key, slot in bindings.items():
            shortcut = QShortcut(key, self)
            shortcut.setContext(Qt.ApplicationShortcut)
            shortcut.activated.connect(slot)

        # Return/Enter are bound per-tree-view (WidgetShortcut) rather than
        # application-wide: an application-wide shortcut would steal the key
        # press away from the path bar's own QLineEdit before its
        # returnPressed signal could ever fire.
        for pane in (self.left_pane, self.right_pane):
            for key in ("Return", "Enter"):
                shortcut = QShortcut(key, pane.view)
                shortcut.setContext(Qt.WidgetShortcut)
                shortcut.activated.connect(pane.enter_selected)

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------
    def switch_pane(self) -> None:
        target = self._other_pane()
        self._active_pane = target
        target.view.setFocus()

    def go_up(self) -> None:
        self._active_pane.go_up()

    def refresh_panes(self) -> None:
        self.left_pane.refresh()
        self.right_pane.refresh()

    def focus_active_path(self) -> None:
        self._active_pane.focus_path_edit()

    def _open_with_default_app(self, path: str) -> None:
        # Building a file:// URL by string concatenation breaks on Windows
        # backslash separators (and thus on any path containing them,
        # regardless of spaces or non-ASCII characters); QUrl.fromLocalFile
        # converts separators and percent-encodes the path correctly.
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    # ------------------------------------------------------------------
    # File operations
    # ------------------------------------------------------------------
    def _selected_or_current(self) -> list[str]:
        paths = self._active_pane.selected_paths()
        if paths:
            return paths
        current = self._active_pane.current_index_path()
        return [current] if current else []

    def rename_selected(self) -> None:
        paths = self._selected_or_current()
        if len(paths) != 1:
            QMessageBox.information(self, "Rename", "Select exactly one item to rename.")
            return
        src = paths[0]
        old_name = os.path.basename(src)
        new_name, ok = QInputDialog.getText(self, "Rename", "New name:", text=old_name)
        if not ok or not new_name or new_name == old_name:
            return
        dst = os.path.join(os.path.dirname(src), new_name)
        try:
            os.rename(src, dst)
        except OSError as exc:
            QMessageBox.critical(self, "Rename failed", str(exc))
        self.refresh_panes()

    def view_selected(self) -> None:
        self._open_text_dialog(read_only=True)

    def edit_selected(self) -> None:
        self._open_text_dialog(read_only=False)

    def _open_text_dialog(self, read_only: bool) -> None:
        paths = self._selected_or_current()
        if len(paths) != 1 or os.path.isdir(paths[0]):
            QMessageBox.information(self, "View/Edit", "Select exactly one file.")
            return
        dialog = TextDialog(paths[0], read_only=read_only, parent=self)
        dialog.exec()

    def copy_selected(self) -> None:
        self._transfer(move=False)

    def move_selected(self) -> None:
        self._transfer(move=True)

    def _transfer(self, move: bool) -> None:
        sources = self._selected_or_current()
        if not sources:
            return
        dest_dir = self._other_pane().current_path()

        verb = "Move" if move else "Copy"
        names = "\n".join(os.path.basename(p) for p in sources)
        reply = QMessageBox.question(
            self,
            verb,
            f"{verb} the following item(s) to:\n{dest_dir}\n\n{names}",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if reply != QMessageBox.Yes:
            return

        errors = []
        for src in sources:
            dst = os.path.join(dest_dir, os.path.basename(src))
            try:
                if os.path.abspath(src) == os.path.abspath(dst):
                    raise OSError("Source and destination are the same")
                if move:
                    shutil.move(src, dst)
                elif os.path.isdir(src):
                    shutil.copytree(src, dst)
                else:
                    shutil.copy2(src, dst)
            except (OSError, shutil.Error) as exc:
                errors.append(f"{os.path.basename(src)}: {exc}")

        if errors:
            QMessageBox.warning(self, f"{verb} completed with errors", "\n".join(errors))
        self.refresh_panes()

    def make_directory(self) -> None:
        name, ok = QInputDialog.getText(self, "Make directory", "Directory name:")
        if not ok or not name:
            return
        target = os.path.join(self._active_pane.current_path(), name)
        try:
            os.makedirs(target)
        except OSError as exc:
            QMessageBox.critical(self, "Mkdir failed", str(exc))
        self.refresh_panes()

    def delete_selected(self) -> None:
        targets = self._selected_or_current()
        if not targets:
            return
        names = "\n".join(os.path.basename(p) for p in targets)
        reply = QMessageBox.warning(
            self,
            "Delete",
            f"Delete the following item(s)?\n\n{names}",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        errors = []
        for path in targets:
            try:
                if os.path.isdir(path) and not os.path.islink(path):
                    shutil.rmtree(path)
                else:
                    os.remove(path)
            except OSError as exc:
                errors.append(f"{os.path.basename(path)}: {exc}")

        if errors:
            QMessageBox.warning(self, "Delete completed with errors", "\n".join(errors))
        self.refresh_panes()
