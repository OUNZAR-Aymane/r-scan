# Main application window for R-Scan
# Sets up the GUI layout, buttons, and interactions.
# Uses PySide6 for the interface.

# Imports
from PySide6.QtWidgets import (
    QApplication, 
    QMainWindow, 
    QWidget,
    QSlider,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QDoubleSpinBox,
    QVBoxLayout,
    QCheckBox,
    QSizePolicy,
    QLineEdit,
    QSpinBox,
    QFormLayout,
    QDialogButtonBox,
    QDialog,
    QFileDialog,
    QMessageBox,
)
from interface.custom_widgets.VideoFrame import VideoFrame
from PySide6.QtCore import QSize, Qt, Signal, Slot, QTimer, QTime
from PySide6.QtGui import QFontDatabase, QIcon, QPixmap
import os
from interface.app import settings

#app = QApplication()
#loader = QUiLoader()
#file = QFile('mainwindow.ui')
#file.open(QFile.ReadOnly)
#file.close()

# Load QSS styles
with open('interface/app/app.qss', "r", encoding="utf-8") as f:
    styles = f.read()

# Main application window
class MainWindow(QMainWindow):
    """Main application window for R-Scan. 
    This loads the GUI layout, buttons, and interactions."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("My App")

        btns =[]
        layout = QHBoxLayout()
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        #### BARRE LATERALE GAUCHE ####
        self.left_container = QWidget()
        self.left_bar = QVBoxLayout() 
        self.left_bar.setContentsMargins(0, 0, 0, 0)
        self.left_bar.setSpacing(18)

        # R-Scan logo
        logo = QLabel()
        logo = QLabel()
        pixmap = QPixmap("interface/icons/logo.png")
        logo.setPixmap(pixmap)
        logo.setScaledContents(True)
        logo.setMaximumSize(90, 90) 

        # Mode toggle button
        mode_button = QPushButton("Passive")
        mode_button.setObjectName("modeButton")
        mode_button.setCheckable(True)

        def update_label(checked : bool):
            """Update the passive or Active sensor mode based on its state. (Just a visual toggle.)"""
            mode_button.setText("Active" if checked else "Passive")
            mode_button.setStyleSheet("background-color : #4bd29b" if checked else "background-color : #e66347")

        mode_button.toggled.connect(update_label)

        # CSV logging toggle button
        csv_button = QPushButton("CSV Off")
        csv_button.setObjectName("csvToggleButton")
        csv_button.setCheckable(True)
        csv_button.setToolTip("Toggle CSV logging")

        def toggle_csv_logging(checked):
            """Start or stop CSV logging in the sensor thread."""
            sensor_thread = self.video_frame.th.sensor_thread
            if checked:
                import datetime
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                sensor_thread.start_logging(timestamp)
                csv_button.setText("CSV On")
                csv_button.setStyleSheet("background-color: #4bd29b")
            else:
                sensor_thread.stop_logging()
                csv_button.setText("CSV Off")
                csv_button.setStyleSheet("background-color: #e66347")

        csv_button.toggled.connect(toggle_csv_logging)

        # Screenshot button
        screenshot_button = QPushButton()
        btns.append(screenshot_button)
        screenshot_button.setIcon(QIcon("interface/icons/screenshot.png"))
        screenshot_button.setToolTip("Screenshot")

        def take_screenshot():
            """Take a screenshot of the current video frame."""
            self.video_frame.takeScreenshot()

        screenshot_button.clicked.connect(take_screenshot)

        # Info button
        info_button = QPushButton()
        btns.append(info_button)
        info_button.setObjectName("infoButton")
        info_button.setIcon(QIcon("interface/icons/info.png"))
        info_button.setToolTip("Info")

        def show_info():
            """Show the info dialog."""
            self.info_dialog = InfoDialog(self)
            self.info_dialog.exec()

        info_button.clicked.connect(show_info)

        # R-scan label
        r_scan = QLabel("R-scan")
        r_scan.setFixedHeight(40)
        r_scan.setAlignment(Qt.AlignCenter)
        r_scan.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        r_scan.setObjectName("R-scan")

        # Card connection status label
        self.card_status_label = QLabel("● Simulation")
        self.card_status_label.setObjectName("cardStatusLabel")
        self.card_status_label.setAlignment(Qt.AlignCenter)
        self.card_status_label.setFixedHeight(40)
        self.card_status_label.setProperty("status", "disconnected")

        # Connect to card button
        self.connect_card_button = QPushButton("Connecter")
        self.connect_card_button.setObjectName("connectCardButton")
        self.connect_card_button.setToolTip("Connecter à la carte capteur")
        self.connect_card_button.clicked.connect(self._try_connect_card)
        
        self.left_bar.addWidget(logo, 0, Qt.AlignHCenter)
        self.left_bar.addWidget(mode_button, 0, Qt.AlignHCenter)
        self.left_bar.addWidget(csv_button, 0, Qt.AlignHCenter)
        self.left_bar.addWidget(screenshot_button, 0, Qt.AlignHCenter)
        self.left_bar.addWidget(info_button, 0, Qt.AlignHCenter)
        self.left_bar.addWidget(self.card_status_label, 0, Qt.AlignHCenter)
        self.left_bar.addWidget(self.connect_card_button, 0, Qt.AlignHCenter)
        self.left_bar.addWidget(r_scan, 0, Qt.AlignHCenter)
        
        self.left_container.setLayout(self.left_bar)
        layout.addWidget(self.left_container)
        
        
        ##### VIDEO FRAME IN THE CENTER ####
        self.video_frame = VideoFrame()
        self.video_frame.setObjectName("videoFrame")
        
        # Connect card status signal to update label
        self.video_frame.th.sensor_thread.cardConnectionChanged.connect(self._update_card_status)
        
        video_container = QWidget()
        video_container.setObjectName("videoContainer")
        video_layout = QVBoxLayout()
        video_layout.setContentsMargins(0, 0, 0, 0)
        video_layout.setSpacing(0)
        video_layout.addWidget(self.video_frame)
        video_container.setLayout(video_layout)
        layout.addWidget(video_container)

        ##### BARRE LATERALE DROITE ####
        self.right_container = QWidget()
        self.right_bar = QVBoxLayout()
        self.right_bar.setAlignment(Qt.AlignCenter)
        self.right_bar.setContentsMargins(0, 0, 0, 0)
        self.right_bar.setSpacing(18)

        # Settings button
        settings_button = QPushButton()
        settings_button.setObjectName("settingsButton")
        btns.append(settings_button)
        settings_button.setIcon(QIcon("interface/icons/settings.png"))
        settings_button.setToolTip("Settings")

        def open_settings():
            """Open the settings dialog."""
            # Pass references so the settings window can modify parameters
            self.settings_dialog = SettingsDialog(self)
            self.settings_dialog.exec()

        settings_button.clicked.connect(open_settings)
    
        # Alpha slider
        alpha_slider = QSlider()
        alpha_slider.setMinimum(0)
        alpha_slider.setMaximum(100)
        alpha_slider.setObjectName("alphaSlider")
        alpha_slider.valueChanged.connect(lambda value: self.video_frame.setAlpha(value / 100.0))

        record_icon = QIcon("interface/icons/record.svg")
        stop_icon = QIcon("interface/icons/stop.svg")

        # Record button
        record_button = QPushButton()
        record_button.setObjectName("recordButton")
        record_button.setCheckable(True)
        record_button.setIconSize(QSize(85, 85))
        record_button.setIcon(record_icon)
        record_button.setToolTip("Record")

        # Recording elapsed time label and timer
        self.record_timer_label = QLabel("00:00")
        self.record_timer_label.setObjectName("recordTimerLabel")
        self.record_timer_label.setAlignment(Qt.AlignCenter)
        self.record_timer_label.setFixedWidth(80)
        self.record_timer_label.hide()  # hidden when not recording

        self._record_elapsed = QTime(0, 0, 0)
        self._record_timer = QTimer(self)
        self._record_timer.setInterval(1000)  # tick every second

        def update_record_time():
            """Update the recording elapsed time label every second."""
            self._record_elapsed = self._record_elapsed.addSecs(1)
            self.record_timer_label.setText(self._record_elapsed.toString("mm:ss"))

        self._record_timer.timeout.connect(update_record_time)

        def toggle_recording(checked):
            """Start or stop video recording with CSV data."""
            if checked:
                record_button.setIcon(stop_icon)
                self.video_frame.startRecording()
                self._record_elapsed = QTime(0, 0, 0)
                self.record_timer_label.setText("00:00")
                self.record_timer_label.show()
                self._record_timer.start()
            else:
                record_button.setIcon(record_icon)
                self.video_frame.stopRecording()
                self._record_timer.stop()
                self.record_timer_label.hide()

        record_button.toggled.connect(toggle_recording)

        # Frequency control container
        freq_container = QWidget()
        freq_container.setObjectName('freqContainer')
        freq_container.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        freq_container.setFixedWidth(150)
        freq_container.setObjectName('freq')

        freq_layout = QVBoxLayout()

        title_label = QLabel("Fréquence")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setFixedWidth(120)
        title_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        title_label.setObjectName("title")

        # Frequency spin box
        spin_box = QDoubleSpinBox()
        spin_box.setButtonSymbols(QDoubleSpinBox.NoButtons) 
        spin_box.setAlignment(Qt.AlignCenter)
        spin_box.setObjectName('freqSpin')
        spin_box.setSuffix("Hz")
        spin_box.setDecimals(2)
        spin_box.setMaximum(100.0)
        spin_box.setMinimum(1.0)
        spin_box.setValue(50.0)
        spin_box.setSingleStep(1.0)
        spin_box.setFixedHeight(44)
        spin_box.setFixedWidth(100)
        spin_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)


        plusBtn = QPushButton("+")
        plusBtn.setObjectName("freqPlus")

        minusBtn = QPushButton("-")
        minusBtn.setObjectName("freqMinus")


        def bump(sign):
            """Increment or decrement the frequency spin box value."""
            step = spin_box.singleStep()
            spin_box.setValue(spin_box.value() + sign*step)

        def refresh_buttons():
            """Enable or disable the plus and minus buttons based on spin box value."""
            v = spin_box.value()
            self.video_frame.th.sensor_thread.target_freq = v
            plusBtn.setEnabled(v < spin_box.maximum())
            minusBtn.setEnabled(v > spin_box.minimum())

        plusBtn.clicked.connect(lambda: bump(1))
        minusBtn.clicked.connect(lambda: bump(-1))
        spin_box.valueChanged.connect(refresh_buttons)
        refresh_buttons()


        freq_layout.setAlignment(Qt.AlignCenter)
        freq_layout.addWidget(title_label)
        freq_layout.addWidget(spin_box, )
        freq_container.setLayout(freq_layout)
        
        self.right_bar.addWidget(settings_button, 0, Qt.AlignCenter)

        self.right_bar.addStretch(1)
        self.right_bar.addWidget(record_button, 0, Qt.AlignCenter)
        self.right_bar.addWidget(self.record_timer_label, 0, Qt.AlignCenter)
        self.right_bar.addStretch(2)

        self.right_bar.addWidget(alpha_slider, 0, Qt.AlignCenter)

        self.right_bar.addWidget(freq_container, 0, Qt.AlignCenter)
        self.right_bar.addWidget(plusBtn, 0, Qt.AlignCenter)
        self.right_bar.addWidget(minusBtn, 0, Qt.AlignCenter)

        icon_size = QSize(80, 80)

        # Set icon sizes and button sizes for all buttons in btns
        for btn in btns:
            btn.setIconSize(icon_size)
            btn.setFixedSize(icon_size.width() + 12, icon_size.height() + 12)


        self.right_container.setLayout(self.right_bar)
        layout.addWidget(self.right_container)

        layout.setStretch(0, 0)
        layout.setStretch(1, 1)
        layout.setStretch(2, 0)
        layout.addStretch()

        root = QWidget(self)
        root.setLayout(layout)
        self.setCentralWidget(root)
        self.setWindowTitle("R-Scan")

    def _update_card_status(self, connected: bool):
        """Update the card connection status label and button."""
        if connected:
            self.card_status_label.setText("● Carte connectée")
            self.card_status_label.setProperty("status", "connected")
            self.connect_card_button.setText("Connecté")
            self.connect_card_button.setEnabled(False)
        else:
            self.card_status_label.setText("● Simulation")
            self.card_status_label.setProperty("status", "disconnected")
            self.connect_card_button.setText("Connecter")
            self.connect_card_button.setEnabled(True)
        # Force style refresh
        self.card_status_label.style().unpolish(self.card_status_label)
        self.card_status_label.style().polish(self.card_status_label)

    def _try_connect_card(self):
        """Attempt to connect to the sensor card."""
        sensor_thread = self.video_frame.th.sensor_thread
        sensor_thread.use_card = True
        success = sensor_thread._try_connect_card()
        if not success:
            QMessageBox.warning(
                self,
                "Connexion échouée",
                "Aucune carte capteur trouvée.\n\nVérifiez que la carte est branchée et réessayez.",
                QMessageBox.Ok
            )
        
    def resizeEvent(self, event):
        """Adjust side container widths on window resize."""
        max_col = int(self.width() * 0.15)
        self.left_container.setMaximumWidth(max_col)
        self.right_container.setMaximumWidth(max_col)
        super().resizeEvent(event)



class SettingsDialog(QDialog):
    """Settings dialog to configure save paths and interpolation parameters."""

    def __init__(self, parent=None):
        super().__init__()
        self.setWindowTitle("Settings")
        # Keep the settings window modest in size and disable maximize
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, False)
        self.resize(520, 440)
        self.setMinimumSize(480, 360)
        self.sensor_thread = parent.video_frame.th.sensor_thread
        self.video_thread = parent.video_frame.th

        form_layout = QFormLayout()
        form_layout.setLabelAlignment(Qt.AlignRight)
        form_layout.setHorizontalSpacing(14)
        form_layout.setVerticalSpacing(12)

        def browse_folder_clips():
            """Open a folder dialog to select the video clips save path."""
            dir_path = QFileDialog.getExistingDirectory(self, "Select Video Clips Folder", os.path.abspath("video_clips"))
            if dir_path:
                self.video_path_edit.setText(dir_path)
        
        def browse_folder_screenshots():
            """Open a folder dialog to select the screenshots save path."""
            dir_path = QFileDialog.getExistingDirectory(self, "Select Screenshots Folder", os.path.abspath("screenshots"))
            if dir_path:
                self.screenshot_path_edit.setText(dir_path)


        # Video clips save path
        self.video_path_edit = QLineEdit(self)

        default_video_dir = getattr(self.video_thread, "video_dir", os.path.abspath("video_clips"))
        self.video_path_edit.setText(default_video_dir)
        self.browse_button_clips = QPushButton("Browse", self)
        self.browse_button_clips.clicked.connect(browse_folder_clips)
        self.clips_layout = QHBoxLayout()
        self.clips_layout.addWidget(self.video_path_edit)
        self.clips_layout.addWidget(self.browse_button_clips)
        form_layout.addRow("Video clips folder:", self.clips_layout)

        # Screenshots save path (not yet wired, but configurable)
        self.screenshot_path_edit = QLineEdit(self)
        default_screenshot_dir = getattr(self.video_thread, "screenshot_dir", os.path.abspath("screenshots"))
        self.screenshot_path_edit.setText(default_screenshot_dir)
        self.screenshots_layout = QHBoxLayout()
        self.browse_button_screenshots = QPushButton("Browse", self)
        self.browse_button_screenshots.clicked.connect(browse_folder_screenshots)
        self.screenshots_layout.addWidget(self.screenshot_path_edit)
        self.screenshots_layout.addWidget(self.browse_button_screenshots)
        form_layout.addRow("Screenshots folder:", self.screenshots_layout)

        # CSV save path
        def browse_folder_csv():
            """Open a folder dialog to select the CSV save path."""
            dir_path = QFileDialog.getExistingDirectory(self, "Select CSV Folder", os.path.abspath("csv"))
            if dir_path:
                self.csv_path_edit.setText(dir_path)

        self.csv_path_edit = QLineEdit(self)
        default_csv_dir = getattr(self.sensor_thread, "csv_dir", os.path.abspath("csv"))
        self.csv_path_edit.setText(default_csv_dir)
        self.csv_layout = QHBoxLayout()
        self.browse_button_csv = QPushButton("Browse", self)
        self.browse_button_csv.clicked.connect(browse_folder_csv)
        self.csv_layout.addWidget(self.csv_path_edit)
        self.csv_layout.addWidget(self.browse_button_csv)
        form_layout.addRow("CSV folder:", self.csv_layout)

        # Interpolation output height/width
        self.out_h_spin = QSpinBox(self)
        self.out_h_spin.setRange(8, 1024)
        self.out_h_spin.setValue(getattr(self.sensor_thread, "grid_size")[0])
        form_layout.addRow("Interpolation out_h:", self.out_h_spin)

        self.out_w_spin = QSpinBox(self)
        self.out_w_spin.setRange(8, 1024)
        self.out_w_spin.setValue(getattr(self.sensor_thread, "grid_size")[1])
        form_layout.addRow("Interpolation out_w:", self.out_w_spin)

        # Interpolation spline degrees kx, ky
        self.kx_spin = QSpinBox(self)
        self.kx_spin.setRange(1, 5)
        self.kx_spin.setValue(getattr(self.sensor_thread, "kx"))
        form_layout.addRow("Spline degree kx:", self.kx_spin)

        self.ky_spin = QSpinBox(self)
        self.ky_spin.setRange(1, 5)
        self.ky_spin.setValue(getattr(self.sensor_thread, "ky"))
        form_layout.addRow("Spline degree ky:", self.ky_spin)

        # Buttons
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, self)
        buttons.accepted.connect(self.apply_and_close)
        buttons.rejected.connect(self.close)

        main_layout = QVBoxLayout()
        main_layout.addLayout(form_layout)
        main_layout.addWidget(buttons)

        self.setLayout(main_layout)
        # Local styling to stay in-theme without touching global QSS
        self.setStyleSheet(
            """
            QLabel {
                color: #333;
                font-size: 14px;
            }
            QLineEdit, QSpinBox {
                border: 1px solid #e66347;
                border-radius: 10px;
                padding: 8px 10px;
                font-size: 14px;
                color: #333;
            }
            QSpinBox::up-button, QSpinBox::down-button {
                background: #e66347;
                border: none;
                width: 22px;
                margin: 3px 4px;
                border-radius: 6px;
            }
            QSpinBox::up-button:pressed, QSpinBox::down-button:pressed {
                background: #c45a40;
            }
            QSpinBox::up-arrow {
                image: url(interface/icons/arrow-up.svg);
                width: 10px;
                height: 10px;
            }
            QSpinBox::down-arrow {
                image: url(interface/icons/arrow-down.svg);
                width: 10px;
                height: 10px;
            }

            QLineEdit:focus, QSpinBox:focus {
                border-color: #4bd29b;
            }
            QDialogButtonBox QPushButton {
                background-color: #4bd29b;
                color: white;
                border-radius: 10px;
                padding: 10px 16px;
                min-width: 96px;
            }
            QDialogButtonBox QPushButton:pressed {
                background-color: #37986f;
            }
            QPushButton {
                font-size: 14px;
                padding: 6px 12px;
                border-radius: 8px;
                margin : 4px;
            }
            """
        )

    def apply_and_close(self):
        """Apply settings to threads and persist them."""
        # Update video clips directory
        video_dir = self.video_path_edit.text().strip() or "video_clips"
        if not os.path.isabs(video_dir):
            video_dir = os.path.abspath(video_dir)
        self.video_thread.video_dir = video_dir

        # Update (placeholder) screenshot directory
        screenshot_dir = self.screenshot_path_edit.text().strip() or "screenshots"
        if not os.path.isabs(screenshot_dir):
            screenshot_dir = os.path.abspath(screenshot_dir)
        self.video_thread.screenshot_dir = screenshot_dir

        # Update CSV directory
        csv_dir = self.csv_path_edit.text().strip() or "csv"
        if not os.path.isabs(csv_dir):
            csv_dir = os.path.abspath(csv_dir)
        self.sensor_thread.csv_dir = csv_dir

        # Update interpolation parameters
        out_h = self.out_h_spin.value()
        out_w = self.out_w_spin.value()
        self.sensor_thread.grid_size = (out_h, out_w)
        self.sensor_thread.kx = self.kx_spin.value()
        self.sensor_thread.ky = self.ky_spin.value()

        # Persist to settings file
        settings.set("video_dir", video_dir)
        settings.set("screenshot_dir", screenshot_dir)
        settings.set("csv_dir", csv_dir)
        settings.set("grid_size_h", out_h)
        settings.set("grid_size_w", out_w)
        settings.set("kx", self.kx_spin.value())
        settings.set("ky", self.ky_spin.value())
        settings.save()

        self.close()


class InfoDialog(QDialog):
    """Information dialog showing button functionalities."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Aide - R-Scan")
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, False)
        self.resize(500, 450)
        self.setMinimumSize(450, 400)

        layout = QVBoxLayout()
        layout.setSpacing(16)
        layout.setContentsMargins(20, 20, 20, 20)

        # Title
        title = QLabel("Guide des boutons")
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #e66347;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Button descriptions
        buttons_info = [
            ("interface/icons/logo.png", "Logo R-Scan", "Logo de l'application R-Scan"),
            ("interface/icons/screenshot.png", "Screenshot", "Prendre une capture d'écran de la vidéo actuelle"),
            ("interface/icons/settings.png", "Paramètres", "Configurer les dossiers de sauvegarde et les paramètres d'interpolation"),
            ("interface/icons/record.svg", "Enregistrer", "Démarrer/arrêter l'enregistrement vidéo avec CSV"),
            ("interface/icons/info.png", "Info", "Afficher cette aide"),
        ]

        # Create button info rows
        for icon_path, name, description in buttons_info:
            row = QHBoxLayout()
            row.setSpacing(12)

            icon_label = QLabel()
            icon_label.setPixmap(QPixmap(icon_path).scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            icon_label.setFixedSize(50, 50)
            row.addWidget(icon_label)

            text_layout = QVBoxLayout()
            text_layout.setSpacing(2)

            name_label = QLabel(name)
            name_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #333;")
            text_layout.addWidget(name_label)

            desc_label = QLabel(description)
            desc_label.setStyleSheet("font-size: 13px; color: #666;")
            desc_label.setWordWrap(True)
            text_layout.addWidget(desc_label)

            row.addLayout(text_layout, 1)
            layout.addLayout(row)

        # Additional info for toggle buttons
        layout.addSpacing(10)
        toggle_info = QLabel(
            "<b>Boutons à bascule :</b><br>"
            "• <b>Passive/Active</b> : Change le mode de détection<br>"
            "• <b>CSV Off/On</b> : Active/désactive l'enregistrement CSV des données capteur<br>"
            "• <b>Connecter</b> : Tente de se connecter à la carte capteur"
        )
        toggle_info.setStyleSheet("font-size: 13px; color: #333; background: #f5f5f5; padding: 12px; border-radius: 8px;")
        toggle_info.setWordWrap(True)
        layout.addWidget(toggle_info)

        layout.addStretch()

        # Close button
        close_btn = QPushButton("Fermer")
        close_btn.clicked.connect(self.close)
        close_btn.setStyleSheet(
            "background-color: #4bd29b; color: white; font-size: 14px; "
            "padding: 10px 24px; border-radius: 10px;"
        )
        layout.addWidget(close_btn, 0, Qt.AlignCenter)

        self.setLayout(layout)


# -------------------------------------------------#
#               Application setup                  #
# -------------------------------------------------#

def main():
    """Main function to start the R-Scan application."""
    app = QApplication()
    app.setApplicationName("R-Scan")
    app.setWindowIcon(QIcon("interface/icons/logo.png"))

    font_path = "interface/fonts/Raleway/static/Raleway-bold.ttf"
    font_id = QFontDatabase.addApplicationFont(font_path)


    if font_id == -1:
        print(f"Error: Could not load font from {font_path}")
    else:
        # This is a crucial check!
        font_families = QFontDatabase.applicationFontFamilies(font_id)
        print(f"Successfully loaded font families: {font_families}")

    app.setStyle("Fusion")
    app.setStyleSheet(styles)

    # Load persisted settings
    settings.load()

    window = MainWindow()

    # Apply loaded settings to threads
    window.video_frame.th.video_dir = settings.get("video_dir")
    window.video_frame.th.screenshot_dir = settings.get("screenshot_dir")
    window.video_frame.th.sensor_thread.csv_dir = settings.get("csv_dir")
    window.video_frame.th.sensor_thread.grid_size = (
        settings.get("grid_size_h"),
        settings.get("grid_size_w"),
    )
    window.video_frame.th.sensor_thread.kx = settings.get("kx")
    window.video_frame.th.sensor_thread.ky = settings.get("ky")

    window.showMaximized()
    app.exec()

if __name__ == "__main__":
    main()