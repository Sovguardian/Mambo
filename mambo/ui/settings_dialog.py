"""Settings dialog — Audio, Hotkeys, Interface."""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget, QFormLayout, QLineEdit,
    QSpinBox, QDoubleSpinBox, QCheckBox, QComboBox, QPushButton, QLabel, QGroupBox,
    QProgressBar, QScrollArea, QFrame,
)
from PyQt6.QtCore import Qt, QTimer

from mambo.ui.theme import DIALOG_QSS


class SettingsDialog(QDialog):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self._monitor = None
        self.setWindowTitle("Настройки")
        self.setMinimumSize(560, 420)
        self.resize(680, 800)
        self._build()
        self._load_values()
        self._apply_style()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(50)

    def done(self, r):
        self._stop_monitor()
        super().done(r)

    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(12)
        tabs = QTabWidget()
        root.addWidget(tabs)

        # --- Audio ---
        audio_page = QWidget()
        av = QVBoxLayout(audio_page)
        av.setSpacing(12)

        dev_group = QGroupBox("Устройства")
        dev = QFormLayout(dev_group)
        self.input_device = QComboBox()
        self.output_device = QComboBox()
        dev.addRow("Микрофон:", self.input_device)
        dev.addRow("Динамики:", self.output_device)
        test_row = QHBoxLayout()
        self.mic_test = QPushButton("Проверить микрофон")
        self.mic_test.setCheckable(True)
        self.mic_test.clicked.connect(self._toggle_monitor)
        self.spk_test = QPushButton("Проверить динамики")
        self.spk_test.clicked.connect(self._beep)
        test_row.addWidget(self.mic_test)
        test_row.addWidget(self.spk_test)
        dev.addRow(test_row)
        self.meter = QProgressBar()
        self.meter.setRange(0, 100)
        self.meter.setTextVisible(False)
        self.meter.setFixedHeight(8)
        dev.addRow("Уровень:", self.meter)
        av.addWidget(dev_group)

        vol_group = QGroupBox("Громкость")
        vol = QFormLayout(vol_group)
        self.input_volume = self._spin(0.0, 2.0, 0.1, "x")
        self.output_volume = self._spin(0.0, 2.0, 0.1, "x")
        vol.addRow("Громкость микрофона:", self.input_volume)
        vol.addRow("Громкость звука:", self.output_volume)
        av.addWidget(vol_group)

        proc_group = QGroupBox("Обработка голоса")
        proc = QFormLayout(proc_group)
        self.vad_enabled = QCheckBox("Активация голосом (иначе — push-to-talk)")
        proc.addRow(self.vad_enabled)
        self.vad_threshold = self._spin(0.0, 0.5, 0.005, "", 3)
        self.vad_threshold.setToolTip("Смотри на индикатор уровня выше: порог должен быть чуть ниже твоего голоса")
        proc.addRow("Порог активации:", self.vad_threshold)
        self.noise_suppression = QCheckBox("Шумоподавление (RNNoise)")
        proc.addRow(self.noise_suppression)
        self.ns_level = QSpinBox()
        self.ns_level.setRange(1, 3)
        self.ns_level.setSuffix(" (1-3)")
        proc.addRow("Сила подавления:", self.ns_level)
        self.agc = QCheckBox("Автоматическая регулировка усиления")
        proc.addRow(self.agc)
        self.echo_cancellation = QCheckBox("Эхоподавление (пока нет — используй наушники)")
        self.echo_cancellation.setEnabled(False)
        proc.addRow(self.echo_cancellation)
        av.addWidget(proc_group)

        enc_group = QGroupBox("Кодирование")
        enc = QFormLayout(enc_group)
        self.bitrate = QSpinBox()
        self.bitrate.setRange(8000, 128000)
        self.bitrate.setSingleStep(1000)
        self.bitrate.setSuffix(" bps")
        enc.addRow("Битрейт:", self.bitrate)
        av.addWidget(enc_group)
        av.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(audio_page)
        tabs.addTab(scroll, "Звук")

        # --- Hotkeys ---
        hk_page = QWidget()
        hv = QVBoxLayout(hk_page)
        hk_group = QGroupBox("Глобальные клавиши")
        hk = QFormLayout(hk_group)
        self.ptt_key = QLineEdit()
        self.mute_key = QLineEdit()
        self.deafen_key = QLineEdit()
        self.disconnect_key = QLineEdit()
        self.ptt_key.setPlaceholderText("например: v, space, f1")
        self.mute_key.setPlaceholderText("например: ctrl+shift+m")
        self.deafen_key.setPlaceholderText("например: ctrl+shift+d")
        self.disconnect_key.setPlaceholderText("например: ctrl+shift+q")
        hk.addRow("Говорить (PTT):", self.ptt_key)
        hk.addRow("Микрофон вкл/выкл:", self.mute_key)
        hk.addRow("Звук вкл/выкл:", self.deafen_key)
        hk.addRow("Отключиться:", self.disconnect_key)
        hv.addWidget(hk_group)
        note = QLabel("Клавиши глобальные. Комбинации: ctrl+shift+m. Одиночные буквы не срабатывают, "
                      "пока курсор в поле ввода Mambo.")
        note.setStyleSheet("color: #888; font-size: 11px;")
        note.setWordWrap(True)
        hv.addWidget(note)
        hv.addStretch()
        tabs.addTab(hk_page, "Клавиши")

        # --- Interface ---
        ui_page = QWidget()
        uv = QVBoxLayout(ui_page)
        ui_group = QGroupBox("Интерфейс")
        ui = QFormLayout(ui_group)
        self.show_member_list = QCheckBox("Показывать список участников")
        self.sounds = QCheckBox("Звуки событий (вход/выход, сообщения, мьют)")
        self.close_to_tray = QCheckBox("Закрытие окна сворачивает в трей")
        self.auto_reconnect = QCheckBox("Переподключаться при обрыве связи")
        self.autoconnect = QCheckBox("Подключаться к последнему серверу при запуске")
        for w in (self.show_member_list, self.sounds, self.close_to_tray, self.auto_reconnect, self.autoconnect):
            ui.addRow(w)
        uv.addWidget(ui_group)
        uv.addStretch()
        tabs.addTab(ui_page, "Интерфейс")

        # --- buttons ---
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel = QPushButton("Отмена")
        cancel.clicked.connect(self.reject)
        btn_row.addWidget(cancel)
        save = QPushButton("Сохранить")
        save.setObjectName("Primary")
        save.clicked.connect(self._save_and_close)
        btn_row.addWidget(save)
        root.addLayout(btn_row)

    @staticmethod
    def _spin(lo, hi, step, suffix, decimals=1):
        s = QDoubleSpinBox()
        s.setRange(lo, hi)
        s.setSingleStep(step)
        s.setDecimals(decimals)
        s.setSuffix(suffix)
        return s

    # --- mic test / speaker test ---
    def _selected(self, combo):
        return combo.currentText() if combo.currentIndex() > 0 else None

    def _toggle_monitor(self, on):
        self._stop_monitor()
        if not on:
            return
        try:
            from mambo.audio.engine import LevelMonitor
            self._monitor = LevelMonitor(self._selected(self.input_device), self.input_volume.value())
        except Exception as e:
            self.mic_test.setChecked(False)
            self.mic_test.setText(f"Ошибка: {e}"[:60])

    def _stop_monitor(self):
        if self._monitor:
            try:
                self._monitor.stop()
            except Exception:
                pass
            self._monitor = None
        self.meter.setValue(0)

    def _tick(self):
        if self._monitor:
            self.meter.setValue(int(self._monitor.level * 100))

    def _beep(self):
        try:
            from mambo.audio.engine import beep
            beep(self._selected(self.output_device), self.output_volume.value())
        except Exception as e:
            self.spk_test.setText(f"Ошибка: {e}"[:60])

    # --- load / save ---
    def _load_values(self):
        g = self.config.get
        self._populate_audio_devices()
        self.input_volume.setValue(g("audio.input_volume", 1.0))
        self.output_volume.setValue(g("audio.output_volume", 1.0))
        self.vad_enabled.setChecked(g("audio.vad_enabled", False))
        self.vad_threshold.setValue(g("audio.vad_threshold", 0.015))
        self.noise_suppression.setChecked(g("audio.noise_suppression", True))
        self.ns_level.setValue(max(1, g("audio.noise_suppression_level", 3)))
        self.agc.setChecked(g("audio.agc", False))
        self.bitrate.setValue(g("audio.bitrate", 40000))
        self.ptt_key.setText(g("hotkeys.ptt", "v") or "")
        self.mute_key.setText(g("hotkeys.mute") or "")
        self.deafen_key.setText(g("hotkeys.deafen") or "")
        self.disconnect_key.setText(g("hotkeys.disconnect") or "")
        self.show_member_list.setChecked(g("ui.show_member_list", True))
        self.sounds.setChecked(g("ui.sounds", True))
        self.close_to_tray.setChecked(g("ui.close_to_tray", False))
        self.auto_reconnect.setChecked(g("ui.auto_reconnect", True))
        self.autoconnect.setChecked(g("ui.autoconnect", False))

    def _populate_audio_devices(self):
        try:
            import sounddevice as sd
            devices = sd.query_devices()
        except Exception:
            self.input_device.addItem("sounddevice not available")
            self.output_device.addItem("sounddevice not available")
            return
        ins, outs = ["Default"], ["Default"]
        for i, dev in enumerate(devices):
            if dev["max_input_channels"] > 0:
                ins.append(f"{dev['name']} ({i})")
            if dev["max_output_channels"] > 0:
                outs.append(f"{dev['name']} ({i})")
        self.input_device.addItems(ins)
        self.output_device.addItems(outs)
        for combo, key in ((self.input_device, "audio.input_device"), (self.output_device, "audio.output_device")):
            cur = self.config.get(key)
            if cur:
                idx = combo.findText(cur)
                if idx >= 0:
                    combo.setCurrentIndex(idx)

    def _save_and_close(self):
        s = self.config.set
        s("audio.input_device", self._selected(self.input_device))
        s("audio.output_device", self._selected(self.output_device))
        s("audio.input_volume", self.input_volume.value())
        s("audio.output_volume", self.output_volume.value())
        s("audio.vad_enabled", self.vad_enabled.isChecked())
        s("audio.vad_threshold", self.vad_threshold.value())
        s("audio.noise_suppression", self.noise_suppression.isChecked())
        s("audio.noise_suppression_level", self.ns_level.value())
        s("audio.agc", self.agc.isChecked())
        s("audio.bitrate", self.bitrate.value())
        s("hotkeys.ptt", self.ptt_key.text().strip() or None)
        s("hotkeys.mute", self.mute_key.text().strip() or None)
        s("hotkeys.deafen", self.deafen_key.text().strip() or None)
        s("hotkeys.disconnect", self.disconnect_key.text().strip() or None)
        s("ui.show_member_list", self.show_member_list.isChecked())
        s("ui.sounds", self.sounds.isChecked())
        s("ui.close_to_tray", self.close_to_tray.isChecked())
        s("ui.auto_reconnect", self.auto_reconnect.isChecked())
        s("ui.autoconnect", self.autoconnect.isChecked())
        self.accept()

    def _apply_style(self):
        self.setStyleSheet(DIALOG_QSS)
