from PySide6 import QtCore, QtGui
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QApplication, 
    QMainWindow, 
    QWidget,
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QDoubleSpinBox,
    QStackedLayout,
    QVBoxLayout,
    QWidget,
    QSizePolicy
)
from PySide6.QtCore import Qt

with open('custom_widgets\QFrequencyControl.qss', "r", encoding="utf-8") as f:
    styles = f.read()



class FrequencyControl(QWidget):
    def __init__(self, value=50.0, step=1.0, min_value=0.0, max_value=100.0):
        super().__init__()
        self._value = value
        self._min = min_value
        self._max = max_value
        self._step = step

        layout = QVBoxLayout()

        title_label = QLabel("Fréquence")
        title_label.setStyleSheet("""
                                  font-family : 'Raleway'""")
        title_label.setObjectName("title")

        spin_box = QDoubleSpinBox()
        spin_box.setStyleSheet("""
                background-color : white;
                color : black;
                font-family : 'Raleway';
                """)
        spin_box.setSuffix("Hz")
        spin_box.setDecimals(2)
        spin_box.setMaximum(self._max)
        spin_box.setMinimum(self._min)
        spin_box.setValue(self._value)
        spin_box
        spin_box.setSingleStep(self._step)
        spin_box.setButtonSymbols(self.freq.ButtonSymbols.UpDownArrows)  # default
        spin_box.setAlignment(Qt.AlignCenter)


        layout.addWidget(title_label)
        layout.addWidget(spin_box)
        self.setLayout(layout)
        self.setStyleSheet(""" 
                           background-color : #e66347;
                           border-radius : 10px;
                           """)




app = QApplication()

font_path = "fonts/Raleway/static/Raleway-bold.ttf"  # <-- Use the correct path to your font
font_id = QFontDatabase.addApplicationFont(font_path)




if font_id == -1:
    print(f"Error: Could not load font from {font_path}")
else:
    # This is a crucial check!
    font_families = QFontDatabase.applicationFontFamilies(font_id)
    print(f"Successfully loaded font families: {font_families}")


volume = FrequencyControl()
volume.show()
app.exec()