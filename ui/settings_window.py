"""Main settings window with all crosshair controls."""

import os
import sys
import logging
from PySide6.QtCore import Qt, Signal, Slot, QTimer, QPoint
from PySide6.QtGui import QAction, QIcon, QPixmap, QColor
from PySide6.QtWidgets import (
    QWidget, QMainWindow, QVBoxLayout, QHBoxLayout, QTabWidget,
    QLabel, QPushButton, QCheckBox, QComboBox, QSpinBox,
    QGroupBox, QFormLayout, QScrollArea, QMessageBox,
    QSystemTrayIcon, QMenu, QStyle, QLineEdit
)

from crosshair.models import CrosshairSettings, OverlaySettings, ShortcutSettings, AppSettings
from crosshair.renderer import CrosshairRenderer
from ui.preview_widget import PreviewWidget, PreviewControls
from ui.crosshair_controls import CrosshairControls
from ui.multi_game_widget import MultiGameWidget
from overlay.monitor_manager import MonitorManager, MonitorInfo
from winplatform.hotkeys import get_hotkey_manager, HotkeyManager
from storage.settings_store import SettingsStore

logger = logging.getLogger(__name__)


class SettingsWindow(QMainWindow):
    """Main settings window with tabs for all configuration."""

    # Signals
    overlay_toggled = Signal(bool)
    settings_changed = Signal(AppSettings)
    close_requested = Signal()
    force_close_requested = Signal()
        self._create_shortcuts_tab()
        self._create_about_tab()

        # Status bar
        self.status_label = QLabel("Ready")
        self.statusBar().addWidget(self.status_label)
        self.statusBar().setSizeGripEnabled(False)

        # Connect settings store signals
        self.settings_store.settings_changed.connect(self._on_settings_saved)
        self.settings_store.save_error.connect(self._on_save_error)

    def _setup_ui(self):
        """Build the complete settings window and connect persistence signals."""
        self.setWindowTitle("DucksCrosshair Settings")
        self.setMinimumSize(800, 600)
        self.resize(900, 700)

        central = QWidget(self)
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)

        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.TabPosition.North)
        layout.addWidget(self.tabs)

        self._create_general_tab()
        self._create_crosshair_tab()
        self._create_preview_tab()
        self._create_games_tab()
        self._create_shortcuts_tab()
        self._create_about_tab()

        self.status_label = QLabel("Ready")
        self.statusBar().addWidget(self.status_label)
        self.statusBar().setSizeGripEnabled(False)

        self.settings_store.settings_changed.connect(self._on_settings_saved)
        self.settings_store.save_error.connect(self._on_save_error)

    def _create_general_tab(self):
        """Create General settings tab."""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # Left panel - settings
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(16, 16, 16, 16)
        left_layout.setSpacing(12)

        # Overlay enable
        self.overlay_enable_check = QCheckBox("Enable Overlay")
        self.overlay_enable_check.setChecked(self._settings.overlay.enabled)
        self.overlay_enable_check.toggled.connect(self._on_overlay_toggled)
        left_layout.addWidget(self.overlay_enable_check)

        # Monitor selection
        monitor_group = QGroupBox("Monitor")
        monitor_layout = QFormLayout(monitor_group)
        monitor_layout.setSpacing(8)

        self.monitor_combo = QComboBox()
        self._update_monitor_list()
        self.monitor_combo.currentTextChanged.connect(self._on_monitor_changed)
        monitor_layout.addRow("Display:", self.monitor_combo)

        # Refresh monitors button
        refresh_btn = QPushButton("Refresh Monitors")
        refresh_btn.clicked.connect(self._refresh_monitors)
        monitor_layout.addRow("", refresh_btn)

        left_layout.addWidget(monitor_group)

        # Window behavior
        behavior_group = QGroupBox("Window Behavior")
        behavior_layout = QVBoxLayout(behavior_group)
        behavior_layout.setSpacing(8)

        self.always_on_top_check = QCheckBox("Always on Top")
        self.always_on_top_check.setChecked(self._settings.overlay.always_on_top)
        self.always_on_top_check.toggled.connect(self._on_behavior_changed)
        behavior_layout.addWidget(self.always_on_top_check)

        self.click_through_check = QCheckBox("Click Through (mouse passes through)")
        self.click_through_check.setChecked(self._settings.overlay.click_through)
        self.click_through_check.toggled.connect(self._on_behavior_changed)
        behavior_layout.addWidget(self.click_through_check)

        left_layout.addWidget(behavior_group)

        # Opacity
        opacity_group = QGroupBox("Overlay Opacity")
        opacity_layout = QFormLayout(opacity_group)
        self.overlay_opacity_spin = QSpinBox()
        self.overlay_opacity_spin.setRange(1, 100)
        self.overlay_opacity_spin.setValue(int(self._settings.overlay.opacity * 100))
        self.overlay_opacity_spin.setSuffix("%")
        self.overlay_opacity_spin.valueChanged.connect(self._on_behavior_changed)
        opacity_layout.addRow("Opacity:", self.overlay_opacity_spin)
        left_layout.addWidget(opacity_group)

        # Start with Windows
        startup_group = QGroupBox("Startup")
        startup_layout = QVBoxLayout(startup_group)
        self.startup_check = QCheckBox("Start with Windows")
        self.startup_check.setChecked(self._is_startup_enabled())
        self.startup_check.toggled.connect(self._on_startup_toggled)
        startup_layout.addWidget(self.startup_check)
        left_layout.addWidget(startup_group)

        left_layout.addStretch()

        # Right panel - preview
        self.general_preview = PreviewWidget(self._renderer)
        self.general_preview.setMinimumWidth(200)
        self.general_preview.setMaximumWidth(250)

        # Add both panels
        layout.addWidget(left_widget, 2)
        layout.addWidget(self.general_preview, 1)

        self.tabs.addTab(widget, "General")

    def _create_crosshair_tab(self):
        """Create Crosshair settings tab."""
        # Main widget with horizontal layout (controls + preview)
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # Scroll area for many controls (left side)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setMinimumWidth(400)

        self.crosshair_controls = CrosshairControls()
        self.crosshair_controls.settings_changed.connect(self._on_crosshair_changed)
        self.crosshair_controls.reset_requested.connect(self._on_reset_crosshair)

        scroll.setWidget(self.crosshair_controls)

        # Preview widget (right side)
        self.crosshair_preview = PreviewWidget(self._renderer)
        self.crosshair_preview.setMinimumWidth(200)
        self.crosshair_preview.setMaximumWidth(250)

        # Add to layout
        layout.addWidget(scroll, 2)
        layout.addWidget(self.crosshair_preview, 1)

        self.tabs.addTab(widget, "Crosshair")

    def _create_preview_tab(self):
        """Create Preview tab."""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # Preview widget (left side, larger)
        self.preview_widget = PreviewWidget(self._renderer)
        self.preview_widget.setMinimumWidth(400)

        # Controls (right side)
        self.preview_controls = PreviewControls()
        self.preview_controls.background_changed.connect(self._on_preview_background_changed)
        self.preview_controls.zoom_changed.connect(self.preview_widget.set_zoom)
        self.preview_controls.center_mark_toggled.connect(self.preview_widget.set_show_center_mark)

        # Initialize background from saved settings
        saved_bg = getattr(self._settings, "preview_background", "checkerboard")
        idx = self.preview_controls.bg_combo.findText(saved_bg.capitalize())
        if idx >= 0:
            self.preview_controls.bg_combo.setCurrentIndex(idx)
        else:
            self.preview_controls.bg_combo.setCurrentText("Checkerboard")

        # Add to layout with stretch factors
        layout.addWidget(self.preview_widget, 3)
        layout.addWidget(self.preview_controls, 1)

        self.tabs.addTab(widget, "Preview")

    def _create_games_tab(self):
        """Create the multi-game (CS2 / VALORANT / Deadlock) code tab."""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        self.games_widget = MultiGameWidget()
        self.games_widget.set_current_settings(self._settings.crosshair)
        self.games_widget.set_saved_crosshairs(self._settings.saved_crosshairs)
        self.games_widget.settings_imported.connect(self._on_code_imported)
        self.games_widget.code_exported.connect(self._on_code_exported)
        self.games_widget.presets_changed.connect(self._on_presets_changed)

        self.games_preview = PreviewWidget(self._renderer)
        self.games_preview.setMinimumWidth(200)
        self.games_preview.setMaximumWidth(250)
        self.games_preview.set_background(getattr(self._settings, "preview_background", "checkerboard"))

        layout.addWidget(self.games_widget, 2)
        layout.addWidget(self.games_preview, 1)

        self.tabs.addTab(widget, "Games")

    def _create_shortcuts_tab(self):
        """Create Keyboard Shortcuts tab."""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # Left panel - shortcuts settings
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(16, 16, 16, 16)
        left_layout.setSpacing(12)

        # Shortcuts list
        shortcuts_group = QGroupBox("Global Hotkeys")
        shortcuts_layout = QFormLayout(shortcuts_group)
        shortcuts_layout.setSpacing(8)

        # Toggle overlay
        toggle_overlay_layout = QHBoxLayout()
        self.toggle_overlay_edit = QLineEdit(self._settings.shortcuts.toggle_overlay)
        self.toggle_overlay_edit.setPlaceholderText("Press key combination...")
        self.toggle_overlay_edit.setMaximumWidth(200)
        self.toggle_overlay_edit.installEventFilter(self)
        self._toggle_overlay_edit_active = False
        toggle_overlay_layout.addWidget(self.toggle_overlay_edit)
        self.toggle_overlay_test_btn = QPushButton("Test")
        self.toggle_overlay_test_btn.clicked.connect(lambda: self._test_hotkey("toggle_overlay"))
        toggle_overlay_layout.addWidget(self.toggle_overlay_test_btn)
        shortcuts_layout.addRow("Toggle Overlay:", toggle_overlay_layout)

        # Toggle settings
        toggle_settings_layout = QHBoxLayout()
        self.toggle_settings_edit = QLineEdit(self._settings.shortcuts.toggle_settings)
        self.toggle_settings_edit.setPlaceholderText("Press key combination...")
        self.toggle_settings_edit.setMaximumWidth(200)
        self.toggle_settings_edit.installEventFilter(self)
        self._toggle_settings_edit_active = False
        toggle_settings_layout.addWidget(self.toggle_settings_edit)
        self.toggle_settings_test_btn = QPushButton("Test")
        self.toggle_settings_test_btn.clicked.connect(lambda: self._test_hotkey("toggle_settings"))
        toggle_settings_layout.addWidget(self.toggle_settings_test_btn)
        shortcuts_layout.addRow("Toggle Settings:", toggle_settings_layout)

        # Force close
        force_close_layout = QHBoxLayout()
        self.force_close_edit = QLineEdit(self._settings.shortcuts.force_close)
        self.force_close_edit.setPlaceholderText("Press key or mouse button...")
        self.force_close_edit.setMaximumWidth(200)
        self.force_close_edit.installEventFilter(self)
        force_close_layout.addWidget(self.force_close_edit)
        self.force_close_test_btn = QPushButton("Test")
        self.force_close_test_btn.clicked.connect(lambda: self._test_hotkey("force_close"))
        force_close_layout.addWidget(self.force_close_test_btn)
        shortcuts_layout.addRow("Force Close:", force_close_layout)

            "Press Esc to cancel key capture."
        )
        info_text.setWordWrap(True)
        info_text.setStyleSheet("color: #888; font-size: 11px;")
        info_layout.addWidget(info_text)
        left_layout.addWidget(info_group)

        left_layout.addStretch()

        # Right panel - preview
        self.shortcuts_preview = PreviewWidget(self._renderer)
        self.shortcuts_preview.set_background(getattr(self._settings, "preview_background", "checkerboard"))

    def _create_about_tab(self):
        """Create the About and compatibility information tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        from app.constants import APP_NAME, APP_VERSION
        import PySide6

        info = QGroupBox("Application")
        info_layout = QFormLayout(info)
        info_layout.addRow("Name:", QLabel(APP_NAME))
        info_layout.addRow("Version:", QLabel(APP_VERSION))
        info_layout.addRow("PySide6:", QLabel(PySide6.__version__))
        layout.addWidget(info)

        limits = QGroupBox("Fullscreen and Legacy Game Compatibility")
        limits_layout = QVBoxLayout(limits)
        limits_text = QLabel(
            "• The overlay works best in windowed or borderless-windowed mode.\n"
            "• For CS 1.6 and CS: Source, use -windowed -noborder at your desktop resolution.\n"
            "• This looks fullscreen but keeps Windows desktop composition available to the overlay.\n"
            "• Exclusive fullscreen can bypass desktop overlays; no generic safe overlay can guarantee visibility there.\n"
            "• This app does not inject code into games or bypass anti-cheat systems."
        )
        limits_text.setWordWrap(True)
        limits_layout.addWidget(limits_text)
        layout.addWidget(limits)

        tips = QLabel(
            "If the crosshair disappears, confirm the overlay is enabled, select the correct monitor, "
            "and switch the game to borderless mode."
        )
        tips.setWordWrap(True)
        layout.addWidget(tips)
        layout.addStretch()

        self.about_preview = PreviewWidget(self._renderer)
        self.about_preview.setMaximumWidth(250)
        layout.addWidget(self.about_preview)
        self.tabs.addTab(widget, "About")

    def _load_settings(self):
        """Load persisted settings into every settings control."""
        s = self._settings

        self.overlay_enable_check.setChecked(s.overlay.enabled)
        self.always_on_top_check.setChecked(s.overlay.always_on_top)
        self.click_through_check.setChecked(s.overlay.click_through)
        self.overlay_opacity_spin.setValue(int(s.overlay.opacity * 100))

        self._update_monitor_list()
        monitor_index = self.monitor_combo.findData(s.overlay.monitor_id)
        if monitor_index >= 0:
            self.monitor_combo.setCurrentIndex(monitor_index)

        self.crosshair_controls.load_settings(s.crosshair)
        background = str(getattr(s, "preview_background", "checkerboard")).lower()
        self.preview_controls.bg_combo.setCurrentText(background.capitalize())
        for name in ("general_preview", "crosshair_preview", "preview_widget",
                     "games_preview", "shortcuts_preview", "about_preview"):
            preview = getattr(self, name, None)
            if preview is not None:
                preview.set_background(background)

        self.toggle_overlay_edit.setText(s.shortcuts.toggle_overlay)
        self.toggle_settings_edit.setText(s.shortcuts.toggle_settings)
        if hasattr(self, "force_close_edit"):
            self.force_close_edit.setText(s.shortcuts.force_close)

        self.games_widget.set_current_settings(s.crosshair)
        self.games_widget.set_saved_crosshairs(s.saved_crosshairs)

    def _get_preview_background_name(self) -> str:
        """Return the persisted preview background in combo-box display format."""
        return str(getattr(self._settings, "preview_background", "checkerboard")).capitalize()

    def _update_monitor_list(self):
        """Update monitor combo box."""
        current_data = self.monitor_combo.currentData()
        self.monitor_combo.clear()

        monitors = self.monitor_manager.get_monitors()
        for monitor in monitors:
            text = f"{monitor.name} ({monitor.geometry.width()}x{monitor.geometry.height()})"
            if monitor.is_primary:
                text += " ★"
            self.monitor_combo.addItem(text, monitor.id)

        # Restore selection
        if current_data:
            idx = self.monitor_combo.findData(current_data)
            if idx >= 0:
                self.monitor_combo.setCurrentIndex(idx)
        else:
            # Default to primary
            idx = self.monitor_combo.findData("primary")
            if idx >= 0:
                self.monitor_combo.setCurrentIndex(idx)

    def _refresh_monitors(self):
        """Refresh monitor list."""
        self.monitor_manager._scan_monitors()
        self._update_monitor_list()

    def _register_hotkeys(self):
        """Register shortcuts and report failures instead of silently ignoring them."""
        self.hotkey_manager.unregister_all()
        shortcuts = self._settings.shortcuts
        bindings = [
            ("Toggle Overlay", shortcuts.toggle_overlay, self._on_hotkey_toggle_overlay),
            ("Toggle Settings", shortcuts.toggle_settings, self._on_hotkey_toggle_settings),
            ("Force Close", shortcuts.force_close, self._on_hotkey_force_close),
        ]
        failed = []
        for label, sequence, callback in bindings:
            if not sequence or self.hotkey_manager.register_hotkey(sequence, callback, label) is None:
                failed.append(label)
        if failed:
            self._show_status("Could not register shortcut(s): " + ", ".join(failed), 6000)

    def _on_hotkey_force_close(self):
        """Request a clean application shutdown from the emergency shortcut."""
        self.force_close_requested.emit()

    def _on_hotkey_toggle_overlay(self):
        """Toggle the overlay from its global shortcut."""
        self.overlay_toggled.emit(not self._settings.overlay.enabled)

    def _on_hotkey_toggle_settings(self):
        """Show or hide the settings window from its global shortcut."""
        if self.isVisible():
            self.hide()
        else:
            self.show()
            self.raise_()
            self.activateWindow()

    def _on_settings_saved(self, _settings: AppSettings):
        self._show_status("Saved", 2000)

    def _on_save_error(self, error: str):
        self._show_status("Save error: " + str(error), 5000)

    def _on_code_exported(self, _code: str, _warnings: list):
        self._show_status("Share code exported", 3000)

    def _show_status(self, message: str, timeout: int = 0):
        self.status_label.setText(message)
        if timeout > 0:
            QTimer.singleShot(timeout, lambda: self.status_label.setText("Ready"))

    def _mark_dirty(self):
        """Persist the current settings through the store's debounced writer."""
        self.settings_store.update_full_settings(self._settings)
        self.settings_changed.emit(self._settings)

    def _save_settings(self):
        self.settings_store.force_save()

    def _test_hotkey(self, name: str):
        """Test the selected shortcut action without waiting for a key event."""
        if name == "toggle_overlay":
            self._on_hotkey_toggle_overlay()
        elif name == "toggle_settings":
            self._on_hotkey_toggle_settings()
        elif name == "force_close":
            self._on_hotkey_force_close()

    def _on_overlay_toggled(self, enabled: bool):
        """Handle overlay enable/disable."""
        self._settings.overlay.enabled = enabled
        self.overlay_toggled.emit(enabled)
        self._mark_dirty()

    def _on_monitor_changed(self, text: str):
        """Handle monitor selection change."""
        monitor_id = self.monitor_combo.currentData()
        if monitor_id:
            self._settings.overlay.monitor_id = monitor_id
            self._mark_dirty()

    def _on_behavior_changed(self):
        """Handle window behavior changes."""
        self._settings.overlay.always_on_top = self.always_on_top_check.isChecked()
        self._settings.overlay.click_through = self.click_through_check.isChecked()
        self._settings.overlay.opacity = self.overlay_opacity_spin.value() / 100.0
        self._mark_dirty()

    def _is_startup_enabled(self) -> bool:
        """Check if app is set to start with Windows."""
        try:
            import winreg
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ) as key:
                try:
                    winreg.QueryValueEx(key, "DucksCrosshair")
                    return True
                except FileNotFoundError:
                    return False
        except Exception:
            return False

    def _on_startup_toggled(self, enabled: bool):
        """Handle start with Windows toggle."""
        try:
            import winreg
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
                if enabled:
                    # Add to startup
                    exe_path = sys.executable
                    if exe_path.endswith("python.exe") or exe_path.endswith("pythonw.exe"):
                        # Running from source - use main.py
                        script_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "main.py"))
                        winreg.SetValueEx(key, "DucksCrosshair", 0, winreg.REG_SZ, f'"{exe_path}" "{script_path}"')
                    else:
                        # Running from compiled executable
                        winreg.SetValueEx(key, "DucksCrosshair", 0, winreg.REG_SZ, f'"{exe_path}"')
                else:
                    # Remove from startup
                    try:
                        winreg.DeleteValue(key, "DucksCrosshair")
                    except FileNotFoundError:
                        pass
        except Exception as e:
            logger.warning(f"Failed to update startup setting: {e}")
        self._mark_dirty()

    def _on_crosshair_changed(self, settings: CrosshairSettings):
        """Handle crosshair settings change."""
        self._settings.crosshair = settings
        self._renderer.update_settings(settings)
        for name in ("general_preview", "crosshair_preview", "preview_widget",
                     "games_preview", "shortcuts_preview", "about_preview"):
            preview = getattr(self, name, None)
            if preview is not None:
                preview.update()
        self.games_widget.set_current_settings(settings)
        self.games_widget.set_saved_crosshairs(self._settings.saved_crosshairs)
        self._mark_dirty()

    def _on_reset_crosshair(self):
        """Reset crosshair to defaults."""
        self.crosshair_controls.load_settings(CrosshairSettings())

    def _on_code_imported(self, settings: CrosshairSettings, warnings: list, format_name: str):
        """Handle imported share code settings."""
        self.crosshair_controls.load_settings(settings)
        self._settings.crosshair = settings
        self._mark_dirty()
        self._show_status(f"Imported {format_name}")

    def _on_preview_background_changed(self, background: str):
        """Apply the preview-tab background to every sidebar preview and persist it."""
        self._settings.preview_background = background
        self._mark_dirty()
        for name in ("general_preview", "crosshair_preview", "preview_widget",
                     "games_preview", "shortcuts_preview", "about_preview"):
            preview = getattr(self, name, None)
            if preview is not None:
                preview.set_background(background)

    def _on_presets_changed(self, presets: list):
        """Persist saved crosshair presets from the Games tab."""
        self._settings.saved_crosshairs = list(presets or [])
        self._mark_dirty()


    def _check_hotkey_conflicts(self):
        """Check malformed shortcuts and duplicates within this application."""
        edits = [
            ("Toggle Overlay", self.toggle_overlay_edit.text()),
            ("Toggle Settings", self.toggle_settings_edit.text()),
            ("Force Close", self.force_close_edit.text()),
        ]
        conflicts = []
        parsed = []
        for label, sequence in edits:
            key, _mods, mouse = self.hotkey_manager.parse_hotkey_string_ex(sequence)
            if not key and not mouse:
                conflicts.append(label + " has an invalid key")
            normalized = sequence.strip().upper()
            if normalized:
                parsed.append((label, normalized))
        for i in range(len(parsed)):
            for j in range(i + 1, len(parsed)):
                if parsed[i][1] == parsed[j][1]:
                    conflicts.append("%s and %s use the same shortcut" % (parsed[i][0], parsed[j][0]))

        if conflicts:
            self.conflict_label.setText("Conflicts: " + ", ".join(conflicts))
            self.conflict_label.setStyleSheet("color: #f44336;")
        else:
            self.conflict_label.setText("No conflicts detected")
            self.conflict_label.setStyleSheet("color: #4caf50;")

    def _shortcut_edits(self):
        """All bindable shortcut input fields with their settings attribute."""
        edits = []
        for attr, name in (("toggle_overlay", "toggle_overlay_edit"),
                           ("toggle_settings", "toggle_settings_edit"),
                           ("force_close", "force_close_edit")):
            edit = getattr(self, name, None)
            if edit is not None:
                edits.append((edit, attr))
        return edits

    def eventFilter(self, obj, event):
        """Capture a shortcut after the user focuses its input field."""
        from PySide6.QtCore import QEvent

        edits = dict((edit, attr) for edit, attr in self._shortcut_edits())
        if obj not in edits:
            return super().eventFilter(obj, event)

        if event.type() == QEvent.Type.MouseButtonPress:
            # First click focuses the field. A second click records a mouse button,
            # avoiding the common bug where merely focusing the field binds MouseLeft.
            if getattr(self, "_mouse_capture_armed", None) is not obj:
                self._mouse_capture_armed = obj
                obj.setFocus()
                self._show_status("Press a keyboard shortcut, or click the field again to bind a mouse button.")
                return False
            self._mouse_capture_armed = None
            button_names = {
                Qt.MouseButton.LeftButton: "MouseLeft",
                Qt.MouseButton.RightButton: "MouseRight",
                Qt.MouseButton.MiddleButton: "MouseMiddle",
                Qt.MouseButton.BackButton: "MouseX1",
                Qt.MouseButton.ForwardButton: "MouseX2",
            }
            name = button_names.get(event.button())
            if name:
                parts = self._modifier_parts(event.modifiers())
                parts.append(name)
                self._apply_shortcut(obj, edits[obj], "+".join(parts))
                return True
            return super().eventFilter(obj, event)

        if event.type() == QEvent.Type.KeyPress:
            key = event.key()
            modifiers = event.modifiers()
            if key == Qt.Key.Key_Escape and not (modifiers & ~Qt.KeyboardModifier.NoModifier):
                self._mouse_capture_armed = None
                return True
            if key in (Qt.Key.Key_Control, Qt.Key.Key_Shift, Qt.Key.Key_Alt, Qt.Key.Key_Meta):
                return True
            parts = self._modifier_parts(modifiers)
            key_name = self._key_to_string(key)
            if key_name and (modifiers & Qt.KeyboardModifier.KeypadModifier) and len(key_name) == 1 and key_name.isdigit():
                key_name = "Num" + key_name
            if key_name:
                parts.append(key_name)
                self._apply_shortcut(obj, edits[obj], "+".join(parts))
            return True

        return super().eventFilter(obj, event)

    def _modifier_parts(self, modifiers) -> list:
        parts = []
        if modifiers & Qt.KeyboardModifier.ControlModifier:
            parts.append("Ctrl")
        if modifiers & Qt.KeyboardModifier.ShiftModifier:
            parts.append("Shift")
        if modifiers & Qt.KeyboardModifier.AltModifier:
            parts.append("Alt")
        if modifiers & Qt.KeyboardModifier.MetaModifier:
            parts.append("Win")
        return parts

    def _apply_shortcut(self, obj, attr: str, hotkey_str: str):
        obj.setText(hotkey_str)
        setattr(self._settings.shortcuts, attr, hotkey_str)
        self._mark_dirty()
        self._mouse_capture_armed = None
        self._register_hotkeys()

    def _key_to_string(self, key: int) -> str:
        """Convert Qt key codes to names understood by the global hotkey manager."""
        key_map = {
            Qt.Key.Key_Escape: "Esc", Qt.Key.Key_Tab: "Tab",
            Qt.Key.Key_Backspace: "Backspace", Qt.Key.Key_Return: "Enter",
            Qt.Key.Key_Enter: "Enter", Qt.Key.Key_Space: "Space",
            Qt.Key.Key_F1: "F1", Qt.Key.Key_F2: "F2", Qt.Key.Key_F3: "F3",
            Qt.Key.Key_F4: "F4", Qt.Key.Key_F5: "F5", Qt.Key.Key_F6: "F6",
            Qt.Key.Key_F7: "F7", Qt.Key.Key_F8: "F8", Qt.Key.Key_F9: "F9",
            Qt.Key.Key_F10: "F10", Qt.Key.Key_F11: "F11", Qt.Key.Key_F12: "F12",
            Qt.Key.Key_Left: "Left", Qt.Key.Key_Up: "Up",
            Qt.Key.Key_Right: "Right", Qt.Key.Key_Down: "Down",
            Qt.Key.Key_Home: "Home", Qt.Key.Key_End: "End",
            Qt.Key.Key_PageUp: "PageUp", Qt.Key.Key_PageDown: "PageDown",
            Qt.Key.Key_Insert: "Insert", Qt.Key.Key_Delete: "Delete",
            Qt.Key.Key_Print: "PrintScreen", Qt.Key.Key_ScrollLock: "ScrollLock",
            Qt.Key.Key_Pause: "Pause", Qt.Key.Key_Minus: "Minus",
            Qt.Key.Key_Equal: "Equal",
        }
        if key in key_map:
            return key_map[key]
        if Qt.Key.Key_A <= key <= Qt.Key.Key_Z:
            return chr(key - Qt.Key.Key_A + ord("A"))
        if Qt.Key.Key_0 <= key <= Qt.Key.Key_9:
            return chr(key - Qt.Key.Key_0 + ord("0"))
        return ""

    def closeEvent(self, event):
        """Handle close event - hide instead of close."""
        event.ignore()
        self.hide()
        self.close_requested.emit()

    def showEvent(self, event):
        """Handle show event."""
        super().showEvent(event)
        # Update preview
        self.preview_widget.update()

    def get_settings(self) -> AppSettings:
        """Get current settings."""
        return self._settings