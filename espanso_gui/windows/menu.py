"""Main window menus and selection-dependent actions."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QIcon, QKeySequence
from PySide6.QtWidgets import QApplication, QLineEdit, QMenu, QPlainTextEdit, QStyle, QTextEdit, QToolBar

from ..ui.about_dialog import show_about_dialog


class MenuMixin:
    def _icon(self, sp: QStyle.StandardPixmap) -> QIcon:
        return self.style().standardIcon(sp)

    def _menu_action(
        self, menu: QMenu, title: str, callback: Callable[..., object],
        shortcut: str | QKeySequence.StandardKey | None = None,
        icon: QStyle.StandardPixmap | None = None,
    ) -> QAction:
        action = QAction(title, self)
        if icon is not None:
            action.setIcon(self._icon(icon))
        if shortcut is not None:
            action.setShortcut(shortcut)
        action.triggered.connect(callback)
        menu.addAction(action)
        return action

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("&File")
        self.new_config_action = self._menu_action(
            file_menu, "New Configuration…", self.new_file,
            QKeySequence.StandardKey.New, QStyle.StandardPixmap.SP_FileIcon,
        )
        self.new_config_action.setIconText("New Config…")
        self.save_action = self._menu_action(
            file_menu, "Save", self.save_current_file,
            QKeySequence.StandardKey.Save, QStyle.StandardPixmap.SP_DialogSaveButton,
        )
        self.rename_config_action = self._menu_action(
            file_menu, "Rename Configuration…", self.rename_file, "F2"
        )
        self.duplicate_config_action = self._menu_action(
            file_menu, "Duplicate Configuration…", self.duplicate_file
        )
        self.delete_config_action = self._menu_action(
            file_menu, "Delete Configuration…", self.delete_file,
            icon=QStyle.StandardPixmap.SP_TrashIcon,
        )
        self.delete_config_action.setIconText("Delete Config")
        file_menu.addSeparator()
        self.yaml_action = self._menu_action(file_menu, "Expert YAML…", self.open_yaml_editor, "Ctrl+E")
        self._menu_action(file_menu, "Espanso Configuration…", self.open_espanso_configuration)
        self._menu_action(file_menu, "Espanso GUI Configuration", self.open_espanso_gui_configuration)
        file_menu.addSeparator()
        self._menu_action(file_menu, "Quit", self.close, QKeySequence.StandardKey.Quit)

        edit_menu = self.menuBar().addMenu("&Edit")
        self.text_actions = {}
        for title, method, shortcut in (
            ("Undo", "undo", QKeySequence.StandardKey.Undo),
            ("Redo", "redo", QKeySequence.StandardKey.Redo),
            ("Cut", "cut", QKeySequence.StandardKey.Cut),
            ("Copy", "copy", QKeySequence.StandardKey.Copy),
            ("Paste", "paste", QKeySequence.StandardKey.Paste),
            ("Select All", "selectAll", QKeySequence.StandardKey.SelectAll),
        ):
            if method in ("cut", "selectAll"):
                edit_menu.addSeparator()
            self.text_actions[method] = self._menu_action(
                edit_menu, title, lambda checked=False, method=method: self._edit_text(method), shortcut
            )
        edit_menu.addSeparator()
        self.new_match_action = self._menu_action(edit_menu, "New Match", self.new_match, "Ctrl+Shift+N")
        self.match_actions = [
            self._menu_action(edit_menu, "Duplicate Match", self.duplicate_match, "Ctrl+D"),
            self._menu_action(edit_menu, "Move Match…", self.move_match, "Ctrl+Shift+M"),
            self._menu_action(
                edit_menu, "Delete Match…", self.delete_match,
                "Ctrl+Shift+Delete", QStyle.StandardPixmap.SP_TrashIcon,
            ),
        ]

        search_menu = self.menuBar().addMenu("&Search")
        self.search_action = self._menu_action(
            search_menu, "Search All Configurations…", self.search_all_configurations,
            QKeySequence.StandardKey.Find,
        )
        self.search_action.setIconText("Search…")
        self.filter_action = self._menu_action(
            search_menu, "Filter Current File", self._focus_match_filter, "Ctrl+L"
        )

        tools_menu = self.menuBar().addMenu("&Tools")
        self.playground_action = self._menu_action(tools_menu, "Match Playground", self.toggle_playground, "Ctrl+P")
        self.playground_action.setCheckable(True)
        self.playground_action.setIconText("Playground")
        self.packages_action = self._menu_action(tools_menu, "Packages…", self.open_packages, "Ctrl+Shift+P")
        self._menu_action(tools_menu, "Statistics…", self.open_statistics)
        tools_menu.addSeparator()
        self.start_espanso_action = self._menu_action(
            tools_menu, "Start Espanso", self.start_espanso, icon=QStyle.StandardPixmap.SP_MediaPlay
        )
        self.stop_espanso_action = self._menu_action(
            tools_menu, "Stop Espanso", self.stop_espanso, icon=QStyle.StandardPixmap.SP_MediaStop
        )
        self.restart_espanso_action = self._menu_action(
            tools_menu, "Restart Espanso", self.restart_espanso,
            "Ctrl+Shift+R", QStyle.StandardPixmap.SP_BrowserReload,
        )

        help_menu = self.menuBar().addMenu("&Help")
        self._menu_action(
            help_menu,
            "Check for Updates…",
            lambda: self.check_for_updates(manual=True),
        )
        self._menu_action(
            help_menu,
            "About Espanso GUI",
            lambda: show_about_dialog(self, self.config_path, getattr(self, "espanso_version", None)),
        )
        for menu in (file_menu, edit_menu, search_menu):
            menu.aboutToShow.connect(self._update_menu_actions)
        tools_menu.aboutToShow.connect(self.update_espanso_status)
        self.file_tree.itemSelectionChanged.connect(self._update_menu_actions)
        self.match_table.itemSelectionChanged.connect(self._update_menu_actions)
        QApplication.instance().focusChanged.connect(self._update_menu_actions)
        QApplication.clipboard().dataChanged.connect(self._update_menu_actions)
        self._update_menu_actions()

    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Main Toolbar", self)
        toolbar.setObjectName("MainToolbar")
        toolbar.setMovable(False)
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        toolbar.addAction(self.new_config_action)
        toolbar.addAction(self.save_action)
        toolbar.addAction(self.delete_config_action)
        toolbar.addSeparator()
        toolbar.addAction(self.yaml_action)
        toolbar.addAction(self.search_action)
        toolbar.addAction(self.packages_action)
        toolbar.addAction(self.playground_action)
        toolbar.addSeparator()
        toolbar.addAction(self.restart_espanso_action)
        self.addToolBar(toolbar)

    def _text_editor(self) -> QLineEdit | QTextEdit | QPlainTextEdit | None:
        widget = QApplication.focusWidget()
        if isinstance(widget, (QLineEdit, QTextEdit, QPlainTextEdit)) and widget.window() is self:
            return widget
        return None

    def _edit_text(self, method: str) -> None:
        editor = self._text_editor()
        if editor is not None and editor.isEnabled():
            getattr(editor, method)()
            self._update_menu_actions()

    def _focus_match_filter(self) -> None:
        self.match_filter.setFocus()
        self.match_filter.selectAll()

    def _update_menu_actions(self, *_args) -> None:
        has_file = self.current_file is not None and self.match_sidebar.isEnabled()
        self.save_action.setEnabled(has_file)
        self.yaml_action.setEnabled(has_file)
        self.new_match_action.setEnabled(has_file)
        self.filter_action.setEnabled(has_file)
        files = self.file_tree.selectedItems()
        has_selected_file = bool(files) and isinstance(files[0].data(0, Qt.ItemDataRole.UserRole), Path)
        self.rename_config_action.setEnabled(has_selected_file)
        self.duplicate_config_action.setEnabled(has_selected_file)
        self.delete_config_action.setEnabled(has_selected_file)
        has_match = has_file and 0 <= self.selected_match < len(self.matches)
        rows = self.match_table.selectionModel().selectedRows()
        has_match = has_match and any(
            self.match_table.item(row.row(), 0).data(Qt.ItemDataRole.UserRole) == self.selected_match
            for row in rows
        )
        for action in self.match_actions:
            action.setEnabled(has_match)
        self.duplicate_match_btn.setEnabled(has_match)
        self.move_match_btn.setEnabled(has_match)
        self.delete_match_btn.setEnabled(has_match)

        editor = self._text_editor()
        enabled = {method: False for method in self.text_actions}
        if editor is not None and editor.isEnabled():
            writable = not editor.isReadOnly()
            if isinstance(editor, QLineEdit):
                selected = editor.hasSelectedText()
                has_text = bool(editor.text())
                undo, redo = editor.isUndoAvailable(), editor.isRedoAvailable()
            else:
                selected = editor.textCursor().hasSelection()
                has_text = not editor.document().isEmpty()
                undo, redo = editor.document().isUndoAvailable(), editor.document().isRedoAvailable()
            enabled.update(
                undo=writable and undo, redo=writable and redo,
                cut=writable and selected, copy=selected,
                paste=writable and bool(QApplication.clipboard().text()), selectAll=has_text,
            )
        for method, action in self.text_actions.items():
            action.setEnabled(enabled[method])
