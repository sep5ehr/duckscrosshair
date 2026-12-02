"""Crosshair settings controls for the settings window."""

from PySide6.QtCore import Qt, Signal, Slot
from PySide6.QtGui import QColor, QPixmap, QIcon
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QSlider, QSpinBox, QDoubleSpinBox, QCheckBox,
    QComboBox, QPushButton, QColorDialog, QLineEdit, QSizePolicy
)

from crosshair.models import CrosshairSettings
from crosshair.validation import validate_crosshair_settings, VALIDATION_RANGES

# Default crosshair settings (defined here to avoid circular imports)
DEFAULT_CROSSHAIR = CrosshairSettings(
    gap=2,
    length=6,
    thickness=2,
    size=6,
    color="#00FF00",
    opacity=1.0,
    scale=1.0,
        layout.addWidget(core_group)

        # Color & Opacity group
        color_group = QGroupBox("Color & Opacity")
        color_layout = QGridLayout(color_group)
        color_layout.setSpacing(6)
        color_layout.setColumnStretch(1, 1)

        # Main color
        color_layout.addWidget(QLabel("Main Color:"), 0, 0)
        self.color_btn = ColorButton(DEFAULT_CROSSHAIR.color)
        self.color_btn.color_changed.connect(self._on_color_changed)
        color_layout.addWidget(self.color_btn, 0, 1)

        # Opacity
        self.opacity_control = FloatSliderSpinBox(
            "Opacity", VALIDATION_RANGES["opacity"][0], VALIDATION_RANGES["opacity"][1],
            DEFAULT_CROSSHAIR.opacity, 0.01, 2, ""
        )
        color_layout.addWidget(QLabel("Opacity:"), 1, 0)
        color_layout.addWidget(self.opacity_control, 1, 1)

        layout.addWidget(color_group)

        # Outline group
        outline_group = QGroupBox("Outline")
        outline_layout = QGridLayout(outline_group)
        outline_layout.setSpacing(6)
        outline_layout.setColumnStretch(1, 1)

        self.outline_check = QCheckBox("Enable Outline")
        self.outline_check.setChecked(DEFAULT_CROSSHAIR.outline_enabled)
        self.outline_check.toggled.connect(self._on_outline_toggled)
        outline_layout.addWidget(self.outline_check, 0, 0, 1, 2)

        outline_layout.addWidget(QLabel("Outline Color:"), 1, 0)
        self.outline_color_btn = ColorButton(DEFAULT_CROSSHAIR.outline_color)
        self.outline_color_btn.color_changed.connect(self._on_outline_color_changed)
        outline_layout.addWidget(self.outline_color_btn, 1, 1)

        self.outline_thickness_control = SliderSpinBox(
            "Outline Thickness", VALIDATION_RANGES["outline_thickness"][0],
            VALIDATION_RANGES["outline_thickness"][1],
            DEFAULT_CROSSHAIR.outline_thickness, "px"
        )
        outline_layout.addWidget(self.outline_thickness_control, 2, 0, 1, 2)

        layout.addWidget(outline_group)

        # Special styles group
        style_group = QGroupBox("Special Styles")
        style_layout = QVBoxLayout(style_group)
        style_layout.setSpacing(6)

        self.center_dot_check = QCheckBox("Center Dot")
        self.center_dot_check.setChecked(DEFAULT_CROSSHAIR.center_dot)
        self.center_dot_check.toggled.connect(self._emit_settings)
        style_layout.addWidget(self.center_dot_check)

        self.t_style_check = QCheckBox("T-Style (hide top line)")
        self.t_style_check.setChecked(DEFAULT_CROSSHAIR.t_style)
        self.t_style_check.toggled.connect(self._emit_settings)
        style_layout.addWidget(self.t_style_check)

        self.dot_only_btn = QPushButton("Apply Dot Only Preset")
        self.dot_only_btn.setToolTip("Hide all arms and keep a center dot; choose any color above")
        self.dot_only_btn.clicked.connect(self._apply_dot_only_preset)
        style_layout.addWidget(self.dot_only_btn)

        layout.addWidget(style_group)

        # CS2-specific group
        cs2_group = QGroupBox("CS2 Settings (for share codes)")
        cs2_layout = QGridLayout(cs2_group)
        cs2_layout.setSpacing(6)
        cs2_layout.setColumnStretch(1, 1)

        # Style
        cs2_layout.addWidget(QLabel("Style:"), 0, 0)
        self.style_combo = QComboBox()
        self.style_combo.addItems([
            "Style 0 (Default)",
            "Style 1",
            "Style 2",
            "Style 3",
            "Style 4",
            "Style 5",
            "Style 6",
            "Style 7",
            "Style 8",
            "Style 9 (Static Quad)"
        ])
        self.style_combo.setCurrentIndex(DEFAULT_CROSSHAIR.style)
        self.style_combo.currentIndexChanged.connect(self._emit_settings)
        cs2_layout.addWidget(self.style_combo, 0, 1)

        # Dynamic spread limit
        self.dynamic_spread_control = FloatSliderSpinBox(
            "Dynamic Spread Limit",
            VALIDATION_RANGES["dynamic_spread_limit"][0],
            VALIDATION_RANGES["dynamic_spread_limit"][1],
            DEFAULT_CROSSHAIR.dynamic_spread_limit,
            0.01, 2, ""
        )
        cs2_layout.addWidget(self.dynamic_spread_control, 1, 0, 1, 2)

        # Split distance
        self.split_distance_control = SliderSpinBox(
            "Split Distance",
            VALIDATION_RANGES["split_distance"][0],
            VALIDATION_RANGES["split_distance"][1],
            DEFAULT_CROSSHAIR.split_distance, "px"
        )
        cs2_layout.addWidget(self.split_distance_control, 2, 0, 1, 2)

        # Inner split alpha
        self.inner_alpha_control = SliderSpinBox(
            "Inner Split Alpha",
            VALIDATION_RANGES["inner_split_alpha"][0],
            VALIDATION_RANGES["inner_split_alpha"][1],
            DEFAULT_CROSSHAIR.inner_split_alpha, ""
        )
        cs2_layout.addWidget(self.inner_alpha_control, 3, 0, 1, 2)

        # Outer split alpha
        self.outer_alpha_control = SliderSpinBox(
            "Outer Split Alpha",
            VALIDATION_RANGES["outer_split_alpha"][0],
            VALIDATION_RANGES["outer_split_alpha"][1],
            DEFAULT_CROSSHAIR.outer_split_alpha, ""
        )
        cs2_layout.addWidget(self.outer_alpha_control, 4, 0, 1, 2)

        # Split size ratio
        self.split_ratio_control = FloatSliderSpinBox(
            "Split Size Ratio",
            VALIDATION_RANGES["split_size_ratio"][0],
            VALIDATION_RANGES["split_size_ratio"][1],
            DEFAULT_CROSSHAIR.split_size_ratio,
            0.01, 2, ""
        )
        cs2_layout.addWidget(self.split_ratio_control, 5, 0, 1, 2)

        # Reference resolution
        self.ref_res_control = SliderSpinBox(
            "Reference Resolution",
            VALIDATION_RANGES["reference_resolution"][0],
            VALIDATION_RANGES["reference_resolution"][1],
            DEFAULT_CROSSHAIR.reference_resolution, "px"
        )
        cs2_layout.addWidget(self.ref_res_control, 6, 0, 1, 2)

        # Scope dot scale
        self.scope_scale_control = FloatSliderSpinBox(
            "Scope Dot Scale",
            VALIDATION_RANGES["scope_dot_scale"][0],
            VALIDATION_RANGES["scope_dot_scale"][1],
            DEFAULT_CROSSHAIR.scope_dot_scale,
            0.01, 2, ""
        )
        cs2_layout.addWidget(self.scope_scale_control, 7, 0, 1, 2)

        # Scope dot use crosshair color
        self.scope_color_check = QCheckBox("Scope Dot Uses Crosshair Color")
        self.scope_color_check.setChecked(DEFAULT_CROSSHAIR.scope_dot_use_crosshair_color)
        self.scope_color_check.toggled.connect(self._emit_settings)
        cs2_layout.addWidget(self.scope_color_check, 8, 0, 1, 2)

        layout.addWidget(cs2_group)

        # Reset button
        self.reset_btn = QPushButton("Reset to Defaults")
        self.reset_btn.clicked.connect(self.reset_requested.emit)
        layout.addWidget(self.reset_btn)

        layout.addStretch()

        # Connect all controls
        self._connect_controls()

    def _connect_controls(self):
        """Connect all control signals to emit settings changed."""
        controls = [
            self.gap_control, self.length_control, self.thickness_control,
            self.size_control, self.scale_control, self.opacity_control, self.outline_thickness_control,
            self.dynamic_spread_control, self.split_distance_control,
            self.inner_alpha_control, self.outer_alpha_control,
            self.split_ratio_control, self.ref_res_control, self.scope_scale_control
        ]
        for ctrl in controls:
            ctrl.value_changed.connect(self._emit_settings)

    def _on_color_changed(self, color: str):
        self._emit_settings()

    def _on_outline_color_changed(self, color: str):
        self._emit_settings()

    def _on_outline_toggled(self, checked: bool):
        self.outline_color_btn.setEnabled(checked)
        self.outline_thickness_control.set_enabled(checked)
        self._emit_settings()

    def _emit_settings(self):
        """Emit current settings."""
        self._settings = self.get_settings()
        self.settings_changed.emit(self._settings)

    def get_settings(self) -> CrosshairSettings:
        """Get current settings from controls."""
        return CrosshairSettings(
            gap=self.gap_control.value(),
            length=self.length_control.value(),
            thickness=self.thickness_control.value(),
            size=self.size_control.value(),
            scale=self.scale_control.value(),
        self.color_btn.set_color(settings.color)
        self.opacity_control.set_value(settings.opacity)
        self.outline_check.setChecked(settings.outline_enabled)
        self.outline_color_btn.set_color(settings.outline_color)
        self.outline_thickness_control.set_value(settings.outline_thickness)
        self.center_dot_check.setChecked(settings.center_dot)
        self.t_style_check.setChecked(settings.t_style)
        self.style_combo.setCurrentIndex(settings.style)
        self.dynamic_spread_control.set_value(settings.dynamic_spread_limit)
        self.split_distance_control.set_value(settings.split_distance)
        self.inner_alpha_control.set_value(settings.inner_split_alpha)
        self.outer_alpha_control.set_value(settings.outer_split_alpha)
        self.split_ratio_control.set_value(settings.split_size_ratio)
        self.ref_res_control.set_value(settings.reference_resolution)
        self.scope_scale_control.set_value(settings.scope_dot_scale)
        self.scope_color_check.setChecked(settings.scope_dot_use_crosshair_color)

        # Update outline enabled state
        self._on_outline_toggled(settings.outline_enabled)

    def _apply_dot_only_preset(self):
        """Apply a dot-only layout while preserving the selected color and outline."""
        self.gap_control.set_value(0)
        self.length_control.set_value(0)
        self.center_dot_check.setChecked(True)
        self._emit_settings()

    def load_settings(self, settings: CrosshairSettings):
        """Public method to load settings."""
        self._load_settings(settings)
        self._emit_settings()