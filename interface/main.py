# This Python file uses the following encoding: utf-8
import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QFile
from PySide6.QtUiTools import QUiLoader

app = QApplication()
loader = QUiLoader()
file = QFile('mainwindow.ui')
file.open(QFile.ReadOnly)
window = loader.load(file)
file.close()

window.show()
app.exec()
