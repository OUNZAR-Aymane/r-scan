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
    QSizePolicy
)
from interface.custom_widgets.VideoFrame import VideoFrame
from PySide6.QtCore import QSize, Qt, Signal, Slot
from PySide6.QtGui import QFontDatabase, QIcon, QPixmap

#app = QApplication()
#loader = QUiLoader()
#file = QFile('mainwindow.ui')
#file.open(QFile.ReadOnly)
#file.close()


with open('interface/app/app.qss', "r", encoding="utf-8") as f:
    styles = f.read()


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("My App")

        btns =[]
        layout = QHBoxLayout()
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        self.left_container = QWidget()
        self.left_bar = QVBoxLayout() 
        self.left_bar.setContentsMargins(0, 0, 0, 0)
        self.left_bar.setSpacing(18)

        logo = QLabel()
        logo = QLabel()
        pixmap = QPixmap("interface/icons/logo.png")
        logo.setPixmap(pixmap)
        logo.setScaledContents(True)
        logo.setMaximumSize(90, 90) 


        field_button = QCheckBox()
        field_button.setObjectName("powerSwitch")
        field_button.setTristate(False)
        field_button.setChecked(True)
        field_button.setFixedSize(76, 40)




        mode_button = QPushButton("Passive")
        mode_button.setObjectName("modeButton")
        mode_button.setCheckable(True)

        def update_label(checked):
            mode_button.setText("Active" if checked else "Passive")
            mode_button.setStyleSheet("background-color : #4bd29b" if checked else "background-color : #e66347")

        mode_button.toggled.connect(update_label)


        download_button = QPushButton()
        btns.append(download_button)
        download_button.setIcon(QIcon("interface/icons/download.png"))
        download_button.setToolTip("Download")

        screenshot_button = QPushButton()
        btns.append(screenshot_button)
        screenshot_button.setIcon(QIcon("interface/icons/screenshot.png"))
        screenshot_button.setToolTip("Screenshot")

        saved_clips_button = QPushButton()
        btns.append(saved_clips_button)
        saved_clips_button.setIcon(QIcon("interface/icons/bookmark.png"))
        saved_clips_button.setToolTip("Saved clips")


        info_button = QPushButton()
        btns.append(info_button)
        info_button.setObjectName("infoButton")
        info_button.setIcon(QIcon("interface/icons/info.png"))
        info_button.setToolTip("Info")


        r_scan = QLabel("R-scan")
        r_scan.setFixedHeight(40)
        r_scan.setAlignment(Qt.AlignCenter)
        r_scan.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        r_scan.setObjectName("R-scan")
        
        self.left_bar.addWidget(logo)
        self.left_bar.addWidget(field_button)
        self.left_bar.addWidget(mode_button)
        self.left_bar.addWidget(download_button)
        self.left_bar.addWidget(screenshot_button)
        self.left_bar.addWidget(saved_clips_button)
        self.left_bar.addWidget(info_button)
        self.left_bar.addWidget(r_scan)
        
        

        self.left_container.setLayout(self.left_bar)
        layout.addWidget(self.left_container)


        video_frame = VideoFrame()
        video_frame.setObjectName("videoFrame")
        video_container = QWidget()
        video_container.setObjectName("videoContainer")
        video_layout = QVBoxLayout()
        video_layout.setContentsMargins(0, 0, 0, 0)
        video_layout.setSpacing(0)
        video_layout.addWidget(video_frame)
        video_container.setLayout(video_layout)
        layout.addWidget(video_container)


        self.right_container = QWidget()
        self.right_bar = QVBoxLayout()
        self.right_bar.setAlignment(Qt.AlignCenter)
        self.right_bar.setContentsMargins(0, 0, 0, 0)
        self.right_bar.setSpacing(18)

        settings_button = QPushButton()
        settings_button.setObjectName("settingsButton")
        btns.append(settings_button)
        settings_button.setIcon(QIcon("interface/icons/settings.png"))
        settings_button.setToolTip("Settings")

        alpha_slider = QSlider()
        alpha_slider.setMinimum(0)
        alpha_slider.setMaximum(100)
        alpha_slider.setObjectName("alphaSlider")
        alpha_slider.valueChanged.connect(lambda value: video_frame.setAlpha(value / 100.0))

        record_icon = QIcon("interface/icons/record.png")
        stop_icon = QIcon("interface/icons/stop.png")


        record_button = QPushButton()
        record_button.setObjectName("recordButton")
        record_button.setCheckable(True)
        record_button.setIconSize(QSize(85, 85))
        record_button.setIcon(record_icon)
        record_button.setToolTip("Record")

        def toggle_recording(checked, video_frame):
            if checked:
                record_button.setIcon(stop_icon)
                video_frame.startRecording()
            else:
                record_button.setIcon(record_icon)
                video_frame.stopRecording()

        record_button.toggled.connect(lambda checked: toggle_recording(checked, video_frame))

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
            step = spin_box.singleStep()
            spin_box.setValue(spin_box.value() + sign*step)

        def refresh_buttons():
            v = spin_box.value()
            plusBtn.setEnabled(v < spin_box.maximum())
            minusBtn.setEnabled(v > spin_box.minimum())

        plusBtn.clicked.connect(lambda: bump(1))
        minusBtn.clicked.connect(lambda: bump(-1))
        spin_box.valueChanged.connect(lambda _: refresh_buttons())
        refresh_buttons()


        freq_layout.setAlignment(Qt.AlignCenter)
        freq_layout.addWidget(title_label)
        freq_layout.addWidget(spin_box, )
        freq_container.setLayout(freq_layout)
        
        self.right_bar.addWidget(settings_button, 0, Qt.AlignCenter)

        self.right_bar.addStretch(1)
        self.right_bar.addWidget(record_button, 0, Qt.AlignCenter)
        self.right_bar.addStretch(2)

        self.right_bar.addWidget(alpha_slider, 0, Qt.AlignCenter)

        self.right_bar.addWidget(freq_container, 0, Qt.AlignCenter)
        self.right_bar.addWidget(plusBtn, 0, Qt.AlignCenter)
        self.right_bar.addWidget(minusBtn, 0, Qt.AlignCenter)

        icon_size = QSize(80, 80)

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
    
        
    def resizeEvent(self, event):
        max_col = int(self.width() * 0.15)
        self.left_container.setMaximumWidth(max_col)
        self.right_container.setMaximumWidth(max_col)
        super().resizeEvent(event)





app = QApplication()
app.setApplicationName("R-Scan")
app.setWindowIcon(QIcon("interface/icons/logo.png"))


font_path = "interface/fonts/Raleway/static/Raleway-bold.ttf"  # <-- Use the correct path to your font
font_id = QFontDatabase.addApplicationFont(font_path)




if font_id == -1:
    print(f"Error: Could not load font from {font_path}")
else:
    # This is a crucial check!
    font_families = QFontDatabase.applicationFontFamilies(font_id)
    print(f"Successfully loaded font families: {font_families}")

app.setStyle("Fusion")
app.setStyleSheet(styles) 
window = MainWindow()
window.showMaximized()
app.exec()
