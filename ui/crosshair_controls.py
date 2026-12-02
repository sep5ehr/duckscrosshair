"""Crosshair settings controls for the settings window."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QSlider, QSpinBox, QDoubleSpinBox, QCheckBox,
    QComboBox, QPushButton, QColorDialog, QInputDialog,
)

from crosshair.models import CrosshairSettings
from crosshair.validation import VALIDATION_RANGES

DEFAULT_CROSSHAIR = CrosshairSettings()


class ColorButton(QPushButton):
    """Button that previews a color and opens a color picker."""

    color_changed = Signal(str)

    def __init__(self, color: str = "#000000", parent=None):
        super().__init__(parent)
        self._color = color.upper()
        self.setFixedSize(38, 26)
        self.setToolTip("Click to choose a color; right-click to enter HEX")
        self.clicked.connect(self._pick_color)
        self._update_style()

    def _update_style(self):
        self.setStyleSheet(
            "QPushButton { background-color: %s; border: 1px solid #888; border-radius: 4px; }"
            "QPushButton:hover { border: 2px solid #fff; }" % self._color
        )

    def _pick_color(self):
        dialog = QColorDialog(QColor(self._color), self)
        dialog.setOption(QColorDialog.ColorDialogOption.ShowAlphaChannel, False)
        if dialog.exec():
            self.set_color(dialog.selectedColor().name(QColor.NameFormat.HexRgb))

    def set_color(self, color: str):
        color = (color or "").strip().upper()
        if not color.startswith("#"):
            color = "#" + color
        try:
            if len(color) not in (4, 7):
                return
            int(color[1:], 16)
        except ValueError:
            return
        if color != self._color:
            self._color = color
            self._update_style()
            self.color_changed.emit(color)

    def get_color(self) -> str:
        return self._color

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self._show_hex_input()
            event.accept()
            return
        super().mousePressEvent(event)

    def _show_hex_input(self):
        value, accepted = QInputDialog.getText(
            self, "HEX Color", "Enter #RGB or #RRGGBB:", text=self._color
        )
        if accepted and value.strip():
            self.set_color(value)


class SliderSpinBox(QWidget):
    """Synchronized integer slider and spin box."""

    value_changed = Signal(int)

    def __init__(self, label: str, min_val: int, max_val: int, default: int,
                 suffix: str = "", parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.label = QLabel(label + ":")
        self.label.setMinimumWidth(112)
        self.label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(min_val, max_val)
        self.slider.setValue(default)
        self.slider.setTickInterval(max(1, (max_val - min_val) // 10))

        self.spin = QSpinBox()
        self.spin.setRange(min_val, max_val)
        self.spin.setValue(default)
        if suffix:
            self.spin.setSuffix(" " + suffix)
        self.spin.setMinimumWidth(78)

        self.slider.valueChanged.connect(self.spin.setValue)
        self.spin.valueChanged.connect(self.slider.setValue)
        self.spin.valueChanged.connect(self.value_changed.emit)

        layout.addWidget(self.label)
        layout.addWidget(self.slider, 1)
        layout.addWidget(self.spin)

    def value(self) -> int:
        return self.spin.value()

    def set_value(self, value: int):
        self.spin.setValue(value)

    def set_enabled(self, enabled: bool):
        self.label.setEnabled(enabled)
        self.slider.setEnabled(enabled)
        self.spin.setEnabled(enabled)


class FloatSliderSpinBox(QWidget):
    """Synchronized floating-point slider and spin box."""

    value_changed = Signal(float)

    def __init__(self, label: str, min_val: float, max_val: float, default: float,
                 step: float = 0.01, decimals: int = 2, suffix: str = "", parent=None):
        super().__init__(parent)
        self._multiplier = max(1, int(round(1 / step)))
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.label = QLabel(label + ":")
        self.label.setMinimumWidth(112)
        self.label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(int(round(min_val * self._multiplier)),
                             int(round(max_val * self._multiplier)))
        self.slider.setValue(int(round(default * self._multiplier)))

        self.spin = QDoubleSpinBox()
        self.spin.setRange(min_val, max_val)
        self.spin.setValue(default)
        self.spin.setSingleStep(step)
        self.spin.setDecimals(decimals)
        if suffix:
            self.spin.setSuffix(" " + suffix)
        self.spin.setMinimumWidth(78)

        self.slider.valueChanged.connect(
            lambda value: self.spin.setValue(value / self._multiplier)
        )
        self.spin.valueChanged.connect(
            lambda value: self.slider.setValue(int(round(value * self._multiplier)))
        )
        self.spin.valueChanged.connect(self.value_changed.emit)

        layout.addWidget(self.label)
        layout.addWidget(self.slider, 1)
        layout.addWidget(self.spin)

    def value(self) -> float:
        return self.spin.value()

    def set_value(self, value: float):
        self.spin.setValue(value)

    def set_enabled(self, enabled: bool):
        self.label.setEnabled(enabled)
        self.slider.setEnabled(enabled)
        self.spin.setEnabled(enabled)


class CrosshairControls(QWidget):
    """Complete editable crosshair settings panel."""

    settings_changed = Signal(CrosshairSettings)
    reset_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._settings = CrosshairSettings()
        self._setup_ui()
        self._load_settings(self._settings)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        core_group = QGroupBox("Core Appearance")
        core_layout = QVBoxLayout(core_group)
        self.gap_control = SliderSpinBox("Gap", *VALIDATION_RANGES["gap"], DEFAULT_CROSSHAIR.gap, "px")
        self.length_control = SliderSpinBox("Length", *VALIDATION_RANGES["length"], DEFAULT_CROSSHAIR.length, "px")
        self.thickness_control = SliderSpinBox("Thickness", *VALIDATION_RANGES["thickness"], DEFAULT_CROSSHAIR.thickness, "px")
        self.size_control = SliderSpinBox("Dot Size", *VALIDATION_RANGES["size"], DEFAULT_CROSSHAIR.size, "px")
        self.scale_control = FloatSliderSpinBox("Scale", *VALIDATION_RANGES["scale"], DEFAULT_CROSSHAIR.scale, 0.05, 2, "x")
        for control in (self.gap_control, self.length_control, self.thickness_control,
                        self.size_control, self.scale_control):
            core_layout.addWidget(control)
        layout.addWidget(core_group)

        color_group = QGroupBox("Color and Opacity")
        color_layout = QGridLayout(color_group)
        color_layout.addWidget(QLabel("Main Color:"), 0, 0)
        self.color_btn = ColorButton(DEFAULT_CROSSHAIR.color)
        self.color_btn.color_changed.connect(self._on_color_changed)
        color_layout.addWidget(self.color_btn, 0, 1)
        self.opacity_control = FloatSliderSpinBox(
            "Opacity", *VALIDATION_RANGES["opacity"], DEFAULT_CROSSHAIR.opacity, 0.01, 2
        )
        color_layout.addWidget(self.opacity_control, 1, 0, 1, 2)
        layout.addWidget(color_group)

        outline_group = QGroupBox("Outline")
        outline_layout = QGridLayout(outline_group)
        self.outline_check = QCheckBox("Enable Outline")
        self.outline_check.setChecked(DEFAULT_CROSSHAIR.outline_enabled)
        self.outline_check.toggled.connect(self._on_outline_toggled)
        outline_layout.addWidget(self.outline_check, 0, 0, 1, 2)
        outline_layout.addWidget(QLabel("Outline Color:"), 1, 0)
        self.outline_color_btn = ColorButton(DEFAULT_CROSSHAIR.outline_color)
        self.outline_color_btn.color_changed.connect(self._on_outline_color_changed)
        outline_layout.addWidget(self.outline_color_btn, 1, 1)
        self.outline_thickness_control = SliderSpinBox(
            "Outline Thickness", *VALIDATION_RANGES["outline_thickness"],
            DEFAULT_CROSSHAIR.outline_thickness, "px"
        )
        outline_layout.addWidget(self.outline_thickness_control, 2, 0, 1, 2)
        layout.addWidget(outline_group)

        style_group = QGroupBox("Special Styles")
        style_layout = QVBoxLayout(style_group)
        self.center_dot_check = QCheckBox("Center Dot")
        self.center_dot_check.toggled.connect(self._emit_settings)
        style_layout.addWidget(self.center_dot_check)
        self.t_style_check = QCheckBox("T-Style (hide bottom arm)")
        self.t_style_check.toggled.connect(self._emit_settings)
        style_layout.addWidget(self.t_style_check)
        self.dot_only_btn = QPushButton("Apply Dot Only Preset")
        self.dot_only_btn.setToolTip("Hide all arms and keep a center dot; choose any color above")
        self.dot_only_btn.clicked.connect(self._apply_dot_only_preset)
        style_layout.addWidget(self.dot_only_btn)
        layout.addWidget(style_group)

        cs2_group = QGroupBox("CS2 Settings (for share codes)")
        cs2_layout = QGridLayout(cs2_group)
        cs2_layout.addWidget(QLabel("Style:"), 0, 0)
        self.style_combo = QComboBox()
        self.style_combo.addItems([
            "Style 0 (Default)", "Style 1", "Style 2", "Style 3", "Style 4",
            "Style 5", "Style 6", "Style 7", "Style 8", "Style 9 (Static Quad)"
        ])
        self.style_combo.currentIndexChanged.connect(self._emit_settings)
        cs2_layout.addWidget(self.style_combo, 0, 1)

        self.dynamic_spread_control = FloatSliderSpinBox(
            "Dynamic Spread Limit", *VALIDATION_RANGES["dynamic_spread_limit"],
            DEFAULT_CROSSHAIR.dynamic_spread_limit, 0.01, 2
        )
        self.split_distance_control = SliderSpinBox(
            "Split Distance", *VALIDATION_RANGES["split_distance"],
            DEFAULT_CROSSHAIR.split_distance, "px"
        )
        self.inner_alpha_control = SliderSpinBox(
            "Inner Split Alpha", *VALIDATION_RANGES["inner_split_alpha"],
            DEFAULT_CROSSHAIR.inner_split_alpha
        )
        self.outer_alpha_control = SliderSpinBox(
            "Outer Split Alpha", *VALIDATION_RANGES["outer_split_alpha"],
            DEFAULT_CROSSHAIR.outer_split_alpha
        )
        self.split_ratio_control = FloatSliderSpinBox(
            "Split Size Ratio", *VALIDATION_RANGES["split_size_ratio"],
            DEFAULT_CROSSHAIR.split_size_ratio, 0.01, 2
        )
        self.ref_res_control = SliderSpinBox(
            "Reference Resolution", *VALIDATION_RANGES["reference_resolution"],
            DEFAULT_CROSSHAIR.reference_resolution, "px"
        )
        self.scope_scale_control = FloatSliderSpinBox(
            "Scope Dot Scale", *VALIDATION_RANGES["scope_dot_scale"],
            DEFAULT_CROSSHAIR.scope_dot_scale, 0.01, 2
        )
        cs2_controls = [
            self.dynamic_spread_control, self.split_distance_control,
            self.inner_alpha_control, self.outer_alpha_control,
            self.split_ratio_control, self.ref_res_control, self.scope_scale_control
        ]
        for row, control in enumerate(cs2_controls, start=1):
            cs2_layout.addWidget(control, row, 0, 1, 2)
        self.scope_color_check = QCheckBox("Scope Dot Uses Crosshair Color")
        self.scope_color_check.toggled.connect(self._emit_settings)
        cs2_layout.addWidget(self.scope_color_check, 8, 0, 1, 2)
        layout.addWidget(cs2_group)

        self.reset_btn = QPushButton("Reset to Defaults")
        self.reset_btn.clicked.connect(self.reset_requested.emit)
        layout.addWidget(self.reset_btn)
        layout.addStretch()

        self._connect_controls()

    def _connect_controls(self):
        controls = [
            self.gap_control, self.length_control, self.thickness_control,
            self.size_control, self.scale_control, self.opacity_control,
            self.outline_thickness_control, self.dynamic_spread_control,
            self.split_distance_control, self.inner_alpha_control,
            self.outer_alpha_control, self.split_ratio_control,
            self.ref_res_control, self.scope_scale_control,
        ]
        for control in controls:
            control.value_changed.connect(self._emit_settings)

    def _on_color_changed(self, _color: str):
        self._emit_settings()

    def _on_outline_color_changed(self, _color: str):
        self._emit_settings()

    def _on_outline_toggled(self, checked: bool):
        self.outline_color_btn.setEnabled(checked)
        self.outline_thickness_control.set_enabled(checked)
        self._emit_settings()

    def _emit_settings(self, *_args):
        self._settings = self.get_settings()
        self.settings_changed.emit(self._settings)

    def get_settings(self) -> CrosshairSettings:
        return CrosshairSettings(
            gap=self.gap_control.value(),
            length=self.length_control.value(),
            thickness=self.thickness_control.value(),
            size=self.size_control.value(),
            scale=self.scale_control.value(),
            color=self.color_btn.get_color(),
            opacity=self.opacity_control.value(),
            outline_enabled=self.outline_check.isChecked(),
            outline_color=self.outline_color_btn.get_color(),
            outline_thickness=self.outline_thickness_control.value(),
            center_dot=self.center_dot_check.isChecked(),
            t_style=self.t_style_check.isChecked(),
            style=self.style_combo.currentIndex(),
            dynamic_spread_limit=self.dynamic_spread_control.value(),
            split_distance=self.split_distance_control.value(),
            inner_split_alpha=self.inner_alpha_control.value(),
            outer_split_alpha=self.outer_alpha_control.value(),
            split_size_ratio=self.split_ratio_control.value(),
            reference_resolution=self.ref_res_control.value(),
            scope_dot_scale=self.scope_scale_control.value(),
            scope_dot_use_crosshair_color=self.scope_color_check.isChecked(),
        )

    def _load_settings(self, settings: CrosshairSettings):
        self.gap_control.set_value(settings.gap)
        self.length_control.set_value(settings.length)
        self.thickness_control.set_value(settings.thickness)
        self.size_control.set_value(settings.size)
        self.scale_control.set_value(settings.scale)
        self.color_btn.set_color(settings.color)
        self.opacity_control.set_value(settings.opacity)
        self.outline_check.setChecked(settings.outline_enabled)
        self.outline_color_btn.set_color(settings.outline_color)
        self.outline_thickness_control.set_value(settings.outline_thickness)
        self.center_dot_check.setChecked(settings.center_dot)
        self.t_style_check.setChecked(settings.t_style)
        self.style_combo.setCurrentIndex(max(0, min(9, settings.style)))
        self.dynamic_spread_control.set_value(settings.dynamic_spread_limit)
        self.split_distance_control.set_value(settings.split_distance)
        self.inner_alpha_control.set_value(settings.inner_split_alpha)
        self.outer_alpha_control.set_value(settings.outer_split_alpha)
        self.split_ratio_control.set_value(settings.split_size_ratio)
        self.ref_res_control.set_value(settings.reference_resolution)
        self.scope_scale_control.set_value(settings.scope_dot_scale)
        self.scope_color_check.setChecked(settings.scope_dot_use_crosshair_color)
        self._on_outline_toggled(settings.outline_enabled)

    def _apply_dot_only_preset(self):
        """Apply a dot-only layout while preserving the selected color and outline."""
        self.gap_control.set_value(0)
        self.length_control.set_value(0)
        self.center_dot_check.setChecked(True)
        self._emit_settings()

    def load_settings(self, settings: CrosshairSettings):
        self._load_settings(settings)
        self._emit_settings()
