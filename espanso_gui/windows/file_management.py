"""FileManagementMixin."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QInputDialog, QLabel, QMessageBox, QPlainTextEdit, QTreeWidgetItem, QVBoxLayout
import yaml

from ..config_service import ConfigService
from ..ui.about_dialog import APP_NAME
from ..ui.gui_config_dialog import EspansoGuiConfigDialog
from ..ui.yaml_editor import YamlEditor
from .profile_dialog import EspansoConfigDialog



class FileManagementMixin:
    def load_files(self, selected_path: Path | None = None) -> None:
        self.file_tree.blockSignals(True)
        self.file_tree.clear()
        root = QTreeWidgetItem(["Configs"])
        root.setData(0, Qt.ItemDataRole.UserRole, None)
        self.file_tree.addTopLevelItem(root)

        pkg_root: QTreeWidgetItem | None = None
        if self.config_path.is_dir():
            for path in ConfigService.match_files(self.config_path):
                rel = path.relative_to(self.config_path)
                if rel.parts and rel.parts[0] == "packages":
                    if pkg_root is None:
                        pkg_root = QTreeWidgetItem(["Packages"])
                        pkg_root.setData(0, Qt.ItemDataRole.UserRole, None)
                        self.file_tree.addTopLevelItem(pkg_root)
                    display = "/".join(rel.parts[1:]) if len(rel.parts) > 1 else rel.as_posix()
                    item = QTreeWidgetItem([display])
                    item.setData(0, Qt.ItemDataRole.UserRole, path)
                    pkg_root.addChild(item)
                else:
                    item = QTreeWidgetItem([rel.as_posix()])
                    item.setData(0, Qt.ItemDataRole.UserRole, path)
                    root.addChild(item)
                if path == selected_path:
                    self.file_tree.setCurrentItem(item)

        root.setExpanded(True)
        if pkg_root is not None:
            pkg_root.setExpanded(True)
        self.file_tree.blockSignals(False)
        self._update_menu_actions()
    def _ask_save_changes(self) -> bool:
        if not self.dirty:
            return True
        answer = QMessageBox.question(
            self,
            "Unsaved changes",
            "Save changes before continuing?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save,
        )
        if answer == QMessageBox.StandardButton.Cancel:
            return False
        return answer != QMessageBox.StandardButton.Save or self.save_current_file()
    def on_file_selected(self) -> None:
        selected = self.file_tree.selectedItems()
        if not selected:
            return
        path = selected[0].data(0, Qt.ItemDataRole.UserRole)
        if not isinstance(path, Path) or path == self.current_file:
            return
        if not self._ask_save_changes():
            self.file_tree.blockSignals(True)
            self.file_tree.clearSelection()
            self.file_tree.blockSignals(False)
            return
        self.load_file(path)
    def load_file(self, path: Path) -> None:
        try:
            self.matches, self.document_extra = ConfigService.parse_yaml_document(path)
        except (OSError, ValueError, __import__("yaml").YAMLError) as error:
            QMessageBox.critical(self, "Parse error", f"Could not load {path.name}:\n{error}")
            return
        self.current_file = path
        self.dirty = False
        self.selected_match = -1
        self.match_sidebar.setTitle(f"Matches — {path.name}")
        self._update_document_labels()
        self._set_editor_enabled(True)
        self.refresh_match_table()
        if self.matches:
            self._select_match(0)
            self.on_match_selected()
        else:
            self.clear_match_form()
            self.match_editor_box.setEnabled(False)
            self.delete_match_btn.setEnabled(False)
    def _selected_file_path(self) -> Path | None:
        selected = self.file_tree.selectedItems()
        if not selected:
            return None
        path = selected[0].data(0, Qt.ItemDataRole.UserRole)
        return path if isinstance(path, Path) else None

    def _prompt_yaml_filename(
        self, title: str, prompt: str, *, default: str = "", target_dir: Path | None = None
    ) -> Path | None:
        name, accepted = QInputDialog.getText(self, title, prompt, text=default)
        if not accepted or not name.strip():
            return None
        name = name.strip()
        if not name.endswith(".yml"):
            name += ".yml"
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*\.yml", name):
            QMessageBox.warning(self, "Invalid name", "Use a simple filename ending in .yml.")
            return None
        path = (target_dir or self.config_path) / name
        if path.exists():
            QMessageBox.warning(self, "Already exists", f"{name} already exists.")
            return None
        return path

    def new_file(self) -> None:
        path = self._prompt_yaml_filename("New configuration", "File name (.yml):")
        if path is None:
            return
        try:
            ConfigService.save_yaml(path, [])
        except OSError as error:
            QMessageBox.critical(self, "Create failed", str(error))
            return
        self.load_files(selected_path=path)
        self.load_file(path)

    def rename_file(self) -> None:
        path = self._selected_file_path()
        if path is None:
            return
        if path == self.current_file and not self._ask_save_changes():
            return
        target = self._prompt_yaml_filename(
            "Rename configuration", "New file name (.yml):", default=path.name, target_dir=path.parent
        )
        if target is None:
            return
        try:
            path.rename(target)
        except OSError as error:
            QMessageBox.critical(self, "Rename failed", str(error))
            return
        if path == self.current_file:
            self.current_file = target
            self.match_sidebar.setTitle(f"Matches — {target.name}")
            self._update_document_labels()
        self.load_files(selected_path=target)
        self.statusBar().showMessage(f"Renamed {path.name} to {target.name}", 4000)

    def duplicate_file(self) -> None:
        path = self._selected_file_path()
        if path is None:
            return
        if path == self.current_file and not self._ask_save_changes():
            return
        target = self._prompt_yaml_filename(
            "Duplicate configuration", "File name (.yml):", default=f"{path.stem}_copy.yml", target_dir=path.parent
        )
        if target is None:
            return
        try:
            shutil.copy2(path, target)
        except OSError as error:
            QMessageBox.critical(self, "Duplicate failed", str(error))
            return
        self.load_files(selected_path=target)
        self.load_file(target)
        self.statusBar().showMessage(f"Duplicated {path.name} to {target.name}", 4000)

    def delete_file(self) -> None:
        path = self._selected_file_path()
        if path is None:
            return
        if (
            QMessageBox.question(
                self,
                "Delete configuration",
                f'Really delete "{path.name}"?',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            path.unlink()
        except OSError as error:
            QMessageBox.critical(self, "Delete failed", str(error))
            return
        if path == self.current_file:
            self.current_file = None
            self.matches = []
            self.document_extra = {}
            self.dirty = False
            self._set_editor_enabled(False)
        self.load_files()
    def open_yaml_editor(self) -> None:
        """Open the complete YAML file for advanced Espanso options."""
        if self.current_file is None:
            return
        if not self._ask_save_changes():
            return
        try:
            source = self.current_file.read_text(encoding="utf-8")
        except OSError as error:
            QMessageBox.critical(self, "Open failed", str(error))
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Expert YAML: {self.current_file.name}")
        dialog.resize(900, 650)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Edit the full Espanso YAML document. It is validated before saving."))
        editor = YamlEditor(dialog)
        editor.setPlainText(source)
        layout.addWidget(editor, 1)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        format_btn = buttons.addButton("Format YAML", QDialogButtonBox.ButtonRole.ActionRole)
        format_btn.setShortcut("Ctrl+Shift+F")
        format_btn.setToolTip("Format YAML (Ctrl+Shift+F)")
        format_btn.clicked.connect(editor.format_yaml)
        buttons.rejected.connect(dialog.reject)

        def save_expert_yaml() -> None:
            path = self.current_file
            try:
                ConfigService.save_raw_yaml(path, editor.toPlainText())
                self.load_files(selected_path=path)
                self.load_file(path)
            except (OSError, ValueError, yaml.YAMLError) as error:
                QMessageBox.critical(dialog, "Invalid YAML", str(error))
                return
            self.statusBar().showMessage(f"Saved {self.current_file.name}", 4000)
            dialog.accept()

        buttons.accepted.connect(save_expert_yaml)
        layout.addWidget(buttons)
        dialog.exec()
    def open_espanso_configuration(self) -> None:
        """Open Espanso's config directory without mixing profiles with match files."""
        if not self._ask_save_changes():
            return
        dialog = EspansoConfigDialog(self)
        dialog.exec()

    def open_espanso_gui_configuration(self) -> None:
        if not self._ask_save_changes():
            return
        dialog = EspansoGuiConfigDialog(self)
        if dialog.exec():
            self._update_editor_line_numbers()
            self.config_path = ConfigService.detect_config_path()
            self.current_file = None
            self.matches = []
            self.document_extra = {}
            self.dirty = False
            self._set_editor_enabled(False)
            self.load_files()
            self.statusBar().showMessage(f"Configuration folder: {self.config_path}")
