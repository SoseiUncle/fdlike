"""Single file-list pane backed by QFileSystemModel."""
from __future__ import annotations

import os

from PySide6.QtCore import QDir, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QFileSystemModel,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTreeView,
    QVBoxLayout,
    QWidget,
)


class FilePane(QWidget):
    """A single directory view with a path bar, similar to one side of FD."""

    path_changed = Signal(str)
    activated_path = Signal(str)  # emitted with absolute path when Enter/double-click on a file

    def __init__(self, root_path: str | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.model = QFileSystemModel()
        self.model.setFilter(
            QDir.AllEntries | QDir.NoDotAndDotDot | QDir.AllDirs | QDir.Hidden
        )
        self.model.setRootPath(QDir.rootPath())

        self.path_edit = QLineEdit()
        self.path_edit.returnPressed.connect(self._on_path_edited)

        self.view = QTreeView()
        self.view.setModel(self.model)
        self.view.setSortingEnabled(True)
        self.view.sortByColumn(0, Qt.AscendingOrder)
        self.view.setSelectionMode(QTreeView.ExtendedSelection)
        self.view.setSelectionBehavior(QTreeView.SelectRows)
        self.view.setAlternatingRowColors(True)
        self.view.setRootIsDecorated(False)
        self.view.setUniformRowHeights(True)
        self.view.doubleClicked.connect(self._on_double_clicked)

        # Reasonable default column widths (Name, Size, Type, Date Modified).
        self.view.setColumnWidth(0, 260)
        self.view.setColumnWidth(1, 80)
        self.view.setColumnWidth(2, 100)
        self.view.setColumnWidth(3, 150)

        self.status_label = QLabel()

        top = QHBoxLayout()
        top.addWidget(self.path_edit)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.addLayout(top)
        layout.addWidget(self.view)
        layout.addWidget(self.status_label)

        self.set_root(root_path or os.path.expanduser("~"))

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------
    def set_root(self, path: str) -> bool:
        path = os.path.abspath(path)
        if not os.path.isdir(path):
            return False
        index = self.model.setRootPath(path)
        self.view.setRootIndex(index)
        self.path_edit.setText(path)
        self.path_changed.emit(path)
        self._update_status()
        return True

    def focus_path_edit(self) -> None:
        """Jump straight into the path bar so a directory can be typed in."""
        self.path_edit.setFocus()
        self.path_edit.selectAll()

    def current_path(self) -> str:
        return self.model.filePath(self.view.rootIndex())

    def go_up(self) -> None:
        current = self.current_path()
        parent = os.path.dirname(current.rstrip(os.sep)) or os.sep
        if parent and parent != current:
            self.set_root(parent)

    def refresh(self) -> None:
        self.set_root(self.current_path())

    # ------------------------------------------------------------------
    # Selection helpers
    # ------------------------------------------------------------------
    def selected_paths(self) -> list[str]:
        paths = []
        for index in self.view.selectionModel().selectedRows():
            paths.append(self.model.filePath(index))
        return paths

    def current_index_path(self) -> str | None:
        index = self.view.currentIndex()
        if not index.isValid():
            return None
        return self.model.filePath(index)

    # ------------------------------------------------------------------
    # Internal slots
    # ------------------------------------------------------------------
    def _on_path_edited(self) -> None:
        typed = self.path_edit.text().strip()
        if not typed:
            self.path_edit.setText(self.current_path())
            return
        target = typed if os.path.isabs(typed) else os.path.join(self.current_path(), typed)
        if self.set_root(target):
            self.view.setFocus()
        else:
            self._show_status_message(f"見つかりません: {typed}")

    def _on_double_clicked(self, index) -> None:
        path = self.model.filePath(index)
        if os.path.isdir(path):
            self.set_root(path)
        else:
            self.activated_path.emit(path)

    def enter_selected(self) -> None:
        """Enter the directory under the cursor, or signal activation for a file."""
        path = self.current_index_path()
        if path is None:
            return
        if os.path.isdir(path):
            self.set_root(path)
        else:
            self.activated_path.emit(path)

    def _update_status(self) -> None:
        path = self.current_path()
        try:
            entries = os.listdir(path)
        except OSError:
            entries = []
        dirs = sum(1 for e in entries if os.path.isdir(os.path.join(path, e)))
        files = len(entries) - dirs
        self.status_label.setStyleSheet("")
        self.status_label.setText(f"{dirs} dirs, {files} files")

    def _show_status_message(self, text: str, timeout_ms: int = 3000) -> None:
        """Show a transient, non-blocking message in the status row (no dialog)."""
        self.status_label.setStyleSheet("color: red;")
        self.status_label.setText(text)
        QTimer.singleShot(timeout_ms, self._update_status)
