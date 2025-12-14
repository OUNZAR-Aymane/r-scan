import threading
import cv2
import sys
import os
import numpy as np
from collections import deque
import datetime
import time
from scipy.interpolate import RectBivariateSpline
from PySide6.QtWidgets import  QWidget, QLabel, QApplication, QSizePolicy
from PySide6.QtCore import QThread, Qt, Signal, Slot, QSize, QRectF, QTimer
from PySide6.QtGui import QImage, QPixmap, QPainterPath, QPixmap, QPainter, QPen

#from util.overlay import overlay_images

class VideoThread(QThread):
    changePixmap = Signal(QImage)

    def __init__(self, saveVideo=False):
        super().__init__()
        self.size = QSize()
        self.saveVideo = saveVideo
        self.alpha = 0.0
        self.sensor_thread = SensorThread()
        # Default folders (can be overridden from settings window)
        self.video_dir = os.path.abspath("video_clips")
        self.screenshot_dir = os.path.abspath("screenshots")

    
    @Slot(QSize)
    def setTargetSize(self, size: QSize):
            self.size = size

    def run(self):
        self.isRunning=True
        self.sensor_thread.start()

        cap = cv2.VideoCapture(0)

        def videoWriter(cap):
            frame_width = int(cap.get(3))
            frame_height = int(cap.get(4))
            fps = cap.get(cv2.CAP_PROP_FPS) if cap.get(cv2.CAP_PROP_FPS) > 0 else 30.0
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            video_dir = self.video_dir
            os.makedirs(video_dir, exist_ok=True)
            filename = os.path.join(video_dir, f"{timestamp}.avi")
            out = cv2.VideoWriter(filename, fourcc, fps, (frame_width, frame_height))
            return out
        
        out = None

        while self.isRunning:
            ret, frame = cap.read()
            if ret:
                magnitudes_samples = self.sensor_thread.get_magnitudes_for_frame()
                field_grid = self.sensor_thread.interpolate_field_matrix(magnitudes_samples)
                heatmap = self.sensor_thread.field_to_colormap(field_grid)
                # Overlay
                blended = self.overlay_heatmap_on_frame(frame, heatmap, alpha=self.alpha)

                if self.saveVideo:
                    if out is not None and out.isOpened():
                        out.write(blended)
                    else:
                        out = videoWriter(cap)
                        out.write(blended)
                elif out is not None and out.isOpened():
                    out.release()
                    out = None
                # https://stackoverflow.com/a/55468544/6622587
                rgbImage = cv2.cvtColor(blended, cv2.COLOR_BGR2RGB)
                h, w, ch = rgbImage.shape
                bytesPerLine = ch * w
                convertToQtFormat = QImage(rgbImage.data, w, h, bytesPerLine, QImage.Format_RGB888)
                p = convertToQtFormat.scaled(self.size, Qt.KeepAspectRatio)
                self.changePixmap.emit(p)
        if out is not None:
            out.release()
        cap.release()

    def overlay_heatmap_on_frame(self, frame, heatmap, alpha=0.5):
        """
        Alpha-blend a heatmap (BGR) on top of frame (BGR).
        """
        if heatmap is None:
            return frame

        h, w = frame.shape[:2]
        # Use INTER_NEAREST to preserve sharp pixel edges (blocky look)
        heatmap_resized = cv2.resize(heatmap, (w, h), interpolation=cv2.INTER_NEAREST)

        blended = cv2.addWeighted(heatmap_resized, alpha, frame, 1 - alpha, 0)
        return blended       
    
    def stop(self):
        self.isRunning=False
        self.sensor_thread.stop()
        self.quit()
        self.terminate()

class SensorThread(QThread):
    def __init__(self):
        super().__init__()
        self.now =  time.perf_counter
        self.sensor_rate_hz = 1000
        self.n_cols = 7
        self.n_rows = 5
        self.n_sensors = self.n_cols * self.n_rows
        self.window = 20
        self.buffer_len = 1000 
        self.duration_ms = 100
        self.grid_size = (64, 64)
        self.kx = 3
        self.ky = 3
        self.buffer = deque(maxlen=int(self.buffer_len))
        self.target_freq = 50  # Hz
        self.ys = np.linspace(1, self.n_rows, self.n_rows)  # 5 points in Y
        self.xs = np.linspace(1, self.n_cols, self.n_cols)  # 7 points in X

    def run(self):
        self.isRunning=True
        self.sensor_loop()

    def sensor_loop(self):
        t_start = self.now()
        while self.isRunning:
            t_process = self.now() - t_start

            values_per_sensor = self.read_sensor()
            magnitudes = np.zeros(self.n_sensors)

            start_index = int(t_process * self.sensor_rate_hz) % 100
            idx = (start_index + np.arange(self.window)) % 100

            for i in range(self.n_sensors):
                window = values_per_sensor[i, idx]
                magnitudes[i] = self.extract_targetFrequency_fft(window)
            self.buffer.append(magnitudes)

    def read_sensor(self):
        with open("simulation_values\RSCAN_ValeursSimulées_sur100ms_avecBruitDeMesure.txt", "r") as f:
            lines = f.readlines()
        values_per_sensor = np.zeros((self.n_cols * self.n_rows, self.duration_ms))  # assuming 100 time points per sensor
        for i, line in enumerate(lines):
            numerical_part = line.split("={")[1].strip()
            values_str = numerical_part.rstrip('}').split(',' )
            values_str = values_str[:-1] + values_str[-1].split('};')[:-1]  # remove first empty element
            sensor_values = [float(v.strip()) for v in values_str]
            values_per_sensor[i] = np.array(sensor_values)
        return values_per_sensor
    
    def extract_targetFrequency_fft(self, data):
        # FFT
        fft = np.fft.fft(data)
        freqs = np.fft.fftfreq(len(data), 1/self.sensor_rate_hz)

        # Find the bin closest to 50Hz
        target_bin = np.argmin(np.abs(freqs - self.target_freq))     

        # Get magnitude at 50Hz
        magnitude = 2 * np.abs(fft[target_bin]) / len(data)

        return magnitude
    
    def get_magnitudes_for_frame(self):
        magnitudes = self.buffer[-1] if self.buffer else np.zeros(self.n_sensors)
        return magnitudes.reshape(self.n_rows, self.n_cols)
    
    def interpolate_field_matrix(self, L):
        """
        L: 2D array (5, 7) of sensor values
        Returns: 2D interpolated grid (out_h, out_w)
        """
        if L is None:
            return None

        # Create spline interpolator on the coarse grid
        interp_spline = RectBivariateSpline(self.ys, self.xs, L, kx=self.kx, ky=self.ky)

        # Finer grid
        y_new = np.linspace(1, self.n_rows, self.grid_size[0])
        x_new = np.linspace(1, self.n_cols, self.grid_size[1])
        Z_new = interp_spline(y_new, x_new)  # shape (out_h, out_w)
        return Z_new
    
    def field_to_colormap(self, field_grid, vmin=None, vmax=None):
        if field_grid is None:
            return None

        fg = field_grid.copy()
        fg = np.nan_to_num(fg, nan=0.0)

        if vmin is None:
            vmin = fg.min()
        if vmax is None:
            vmax = fg.max()
        if vmax == vmin:
            vmax = vmin + 1e-6

        norm = (fg - vmin) / (vmax - vmin)
        norm = np.clip(norm, 0, 1)
        img_gray = (norm * 255).astype(np.uint8)

        heatmap = cv2.applyColorMap(img_gray, cv2.COLORMAP_JET)
        return heatmap
    
    def stop(self):
        self.isRunning=False
        self.quit()
        self.terminate()               




class VideoFrame(QLabel):
    sizeChanged = Signal(QSize)

    def __init__(self):
        super().__init__()
        self._img = QImage()
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.recording = False
        self.taking_screenshot = False
        self.th = VideoThread()
        self.sizeChanged.connect(self.th.setTargetSize)
        self.th.changePixmap.connect(self.setImage)
        self.th.start()
    
    def startRecording(self):
        self.recording = True
        self.th.saveVideo = True
    def stopRecording(self):
        self.recording = False
        self.th.saveVideo = False
    
    @Slot(QImage)
    def setImage(self, image):
        self._img = image
        self.update()  # triggers paintEvent()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        p.setRenderHint(QPainter.Antialiasing, True)

        # rounded clipping
        r = 20
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), r, r)
        p.setClipPath(path)

        # background so corners match the container
        p.fillRect(self.rect(), self.palette().window())

        if not self._img.isNull():
            pm = QPixmap.fromImage(self._img)
            # cover & center-crop
            scaled = pm.scaled(self.size(), Qt.KeepAspectRatioByExpanding,
                               Qt.SmoothTransformation)
            dx = (scaled.width()  - self.width())  // 2
            dy = (scaled.height() - self.height()) // 2
            p.drawPixmap(-dx, -dy, scaled)

        def drawBorder(Qt_color):
            # Draw red border
            border_width = 8  # Adjust thickness as needed
            pen = QPen(Qt_color, border_width)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            
            # Draw border inset by half the border width so it stays inside
            border_rect = QRectF(self.rect()).adjusted(
                border_width // 2 - 1, 
                border_width // 2 - 1, 
                -border_width // 2 + 1, 
                -border_width // 2 + 1
            )
            p.drawRoundedRect(border_rect, r, r)
        
        if self.recording:
            drawBorder(Qt.red)
        elif self.taking_screenshot:
            drawBorder(Qt.green)



    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.sizeChanged.emit(self.size())

    def closeEvent(self, e):
        # stop the camera thread cleanly
        if self.th.isRunning():
            self.th.stop()
            self.th.wait()
        super().closeEvent(e)

    def setAlpha(self, alpha):
        self.th.alpha = alpha

    def takeScreenshot(self):
        """Save the current frame to the screenshots folder."""
        if self._img.isNull():
            return None
        self.taking_screenshot = True
        self.update()  # repaint to show border immediately
        screenshot_dir = getattr(self.th, "screenshot_dir", os.path.abspath("screenshots"))
        os.makedirs(screenshot_dir, exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(screenshot_dir, f"screenshot_{timestamp}.png")
        self._img.save(filename)
        # Use QTimer to reset the flag after 300ms without blocking
        QTimer.singleShot(300, self._clearScreenshotBorder)

    def _clearScreenshotBorder(self):
        self.taking_screenshot = False
        self.update()
