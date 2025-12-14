import cv2
import os
import csv
import numpy as np
from collections import deque
import datetime
import time
from scipy.interpolate import RectBivariateSpline
from interface.util import rcom
from PySide6.QtWidgets import  QWidget, QLabel, QApplication, QSizePolicy
from PySide6.QtCore import QThread, Qt, Signal, Slot, QSize, QRectF, QTimer
from PySide6.QtGui import QImage, QPixmap, QPainterPath, QPixmap, QPainter, QPen

#from util.overlay import overlay_images

class VideoThread(QThread):
    """Video capture and processing thread. Emits frames with heatmap overlay."""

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
        """Main video capture and processing loop."""
        self.isRunning=True
        self.sensor_thread.start()

        cap = cv2.VideoCapture(0)

        def videoWriter(cap):
            """Initialize VideoWriter for saving video clips."""
            frame_width = int(cap.get(3))
            frame_height = int(cap.get(4))
            fps = cap.get(cv2.CAP_PROP_FPS) if cap.get(cv2.CAP_PROP_FPS) > 0 else 30.0
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            video_dir = self.video_dir
            os.makedirs(video_dir, exist_ok=True)
            filename = os.path.join(video_dir, f"{timestamp}.avi")
            out = cv2.VideoWriter(filename, fourcc, fps, (frame_width, frame_height))
            # Start CSV logging with same filename
            self.sensor_thread.start_logging(timestamp)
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
                    # Stop CSV logging when video stops
                    self.sensor_thread.stop_logging()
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
        """Stop the video thread and sensor thread cleanly."""
        self.isRunning=False
        self.sensor_thread.stop()
        self.quit()
        self.terminate()

class SensorThread(QThread):
    """Thread to read sensor data from card or simulation, process it, and provide magnitudes."""
    # Signal emitted when card connection status changes (True=connected, False=disconnected)
    cardConnectionChanged = Signal(bool)

    def __init__(self):
        super().__init__()
        self.now = time.perf_counter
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

        # Card reading mode
        self.use_card = False  # Set to True to read from real card
        self.card_connected = False
        self._serial_connection = None

        # CSV directory (can be overridden from settings)
        self.csv_dir = os.path.abspath("csv")

        # CSV logging for card data (only during recording)
        self._csv_file = None
        self._csv_writer = None
        self._is_logging = False
        self._last_logged_timestamp = -1  # Track last written timestamp to avoid duplicates

    def run(self):
        """Main sensor reading and processing loop."""
        self.isRunning=True
        self.sensor_loop()

    def sensor_loop(self):
        """Main loop to read sensor data and process it."""
        t_start = self.now()
        
        simulated_data = self.read_simulatd_data()

        # Try to connect to card if use_card is enabled
        if self.use_card:
            self._try_connect_card()
        
        while self.isRunning:
            t_process = self.now() - t_start

            # Choose data source based on mode and connection status
            if self.use_card and self.card_connected:
                values_per_sensor = self.read_sensor_from_card()
                if values_per_sensor is None:
                    # Card read failed, fallback to simulation
                    values_per_sensor = self.sensor_loop_simulation(simulated_data, t_process)
            else:
                values_per_sensor = self.sensor_loop_simulation(simulated_data, t_process)
            
            magnitudes = np.zeros(self.n_sensors)

            for i in range(self.n_sensors):
                magnitudes[i] = self.extract_targetFrequency_fft(values_per_sensor[i])
            self.buffer.append(magnitudes)

    def read_simulatd_data(self,):
        """Read sensor data from simulation file (TXT)."""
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
    
    def sensor_loop_simulation(self, values_per_sensor, t_process):
        """Get a sliding window of simulated sensor data based on elapsed time."""
        start_index = int(t_process * self.sensor_rate_hz) % 100
        idx = (start_index + np.arange(self.window)) % 100
        window = np.zeros((self.n_sensors, self.window))
        for i in range(self.n_sensors):
            window[i] = values_per_sensor[i, idx]
        return window


    def _try_connect_card(self):
        """Attempt to connect to the sensor card. Returns True if successful."""
        try:
            self._serial_connection = rcom.createSerialConnection(
                "Périphérique série USB", baud=115200, timeout=5
            )
            self.card_connected = True
            self.cardConnectionChanged.emit(True)
            return True
        except Exception as e:
            self.card_connected = False
            self.cardConnectionChanged.emit(False)
            self._serial_connection = None
            return False

    def start_logging(self, base_filename: str):
        """Start CSV logging with same name as video file."""
        if self._is_logging:
            return
        try:
            os.makedirs(self.csv_dir, exist_ok=True)
            csv_path = os.path.join(self.csv_dir, f"{base_filename}.csv")
            self._csv_file = open(csv_path, "w", newline="")
            self._csv_writer = csv.writer(self._csv_file)
            # Write header
            header = ["timestamp"] + [f"sensor_{i}" for i in range(self.n_sensors)]
            self._csv_writer.writerow(header)
            self._is_logging = True
            self._last_logged_timestamp = -1  # Reset for new session
            print(f"Started logging to {csv_path}")
        except Exception as e:
            print(f"Error starting CSV logging: {e}")
            self._is_logging = False

    def stop_logging(self):
        """Stop CSV logging and close file."""
        if self._csv_file:
            try:
                self._csv_file.close()
                print("Stopped logging")
            except Exception as e:
                print(f"Error closing CSV file: {e}")
        self._csv_file = None
        self._csv_writer = None
        self._is_logging = False

    def read_sensor_from_card(self):
        """Read sensor data from the real card via serial connection.
        
        Returns data in the same format as sensor_loop_simulation() for pipeline compatibility.
        Also logs the data to CSV with timestamp from the card.
        """
        if self._serial_connection is None:
            return None
        
        try:
            data, timestamp = rcom.getAllSensorData(self._serial_connection)
            # data is a list of NbAquisition lists, each with NbCellule values
            # We need to convert to shape (n_sensors, n_acquisitions)
            
            n_acquisitions = len(data)
            n_cells = len(data[0]) if data else 0
            
            if n_cells != self.n_sensors:
                print(f"Warning: Expected {self.n_sensors} sensors, got {n_cells}")
            
            # Convert to numpy array: shape (n_sensors, n_acquisitions)
            # data[i][j] = acquisition i, sensor j
            # We want values_per_sensor[sensor_idx, acquisition_idx]
            values_per_sensor = np.zeros((self.n_sensors, n_acquisitions))
            for acq_idx in range(n_acquisitions):
                for sensor_idx in range(min(n_cells, self.n_sensors)):
                    values_per_sensor[sensor_idx, acq_idx] = data[acq_idx][sensor_idx]
            
            # Log to CSV
            self._log_to_csv(timestamp, values_per_sensor)
            
            return values_per_sensor
            
        except Exception as e:
            print(f"Error reading from card: {e}")
            self.card_connected = False
            self.cardConnectionChanged.emit(False)
            return None

    def _log_to_csv(self, last_timestamp, values_per_sensor):
        """Log sensor data to CSV file with individual timestamps per acquisition.
        
        Args:
            last_timestamp: Timestamp of the last (most recent) acquisition from the card
            values_per_sensor: Array of shape (n_sensors, n_acquisitions)
                               where acquisitions are ordered oldest to newest
        
        Each acquisition is 1ms apart, so we calculate individual timestamps
        by subtracting from the last timestamp. Only new data (not already logged)
        is written.
        """
        if not self._is_logging or self._csv_writer is None:
            return
        try:
            n_acquisitions = values_per_sensor.shape[1]
            
            # Calculate timestamp for each acquisition
            # last_timestamp is for the newest (last) acquisition
            # Acquisitions are 1ms apart
            for acq_idx in range(n_acquisitions):
                # Oldest acquisition is at index 0, newest at n_acquisitions-1
                # So timestamp for acq_idx = last_timestamp - (n_acquisitions - 1 - acq_idx)
                acq_timestamp = last_timestamp - (n_acquisitions - 1 - acq_idx)
                
                # Skip if this timestamp was already logged
                if acq_timestamp <= self._last_logged_timestamp:
                    continue
                
                row = [acq_timestamp] + list(values_per_sensor[:, acq_idx])
                self._csv_writer.writerow(row)
            
            # Update last logged timestamp
            self._last_logged_timestamp = last_timestamp
            
            # Flush to ensure data is written
            self._csv_file.flush()
        except Exception as e:
            print(f"Error logging to CSV: {e}")

    def extract_targetFrequency_fft(self, data):
        """ 
        Extract magnitude at target frequency using FFT. 
        data: 1D array of sensor values over time (length = window)
        Returns: magnitude at target frequency
        """
        # FFT
        fft = np.fft.fft(data)
        freqs = np.fft.fftfreq(len(data), 1/self.sensor_rate_hz)

        # Find the bin closest to 50Hz
        target_bin = np.argmin(np.abs(freqs - self.target_freq))     

        # Get magnitude at 50Hz
        magnitude = 2 * np.abs(fft[target_bin]) / len(data)

        return magnitude
    
    def get_magnitudes_for_frame(self):
        """Get the latest magnitudes reshaped as 2D grid for current frame."""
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
        """ Convert field grid to heatmap using JET colormap. """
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
        """Stop the sensor thread cleanly."""
        self.isRunning=False
        self.quit()
        self.terminate()               




class VideoFrame(QLabel):
    """Custom QLabel to display video frames with rounded corners and recording/screenshot borders."""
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
        """Start recording the video."""
        self.recording = True
        self.th.saveVideo = True
    def stopRecording(self):
        """Stop recording the video."""
        self.recording = False
        self.th.saveVideo = False
    
    @Slot(QImage)
    def setImage(self, image):
        """Set the current image to display."""
        self._img = image
        self.update()  # triggers paintEvent()

    def paintEvent(self, e):
        """Custom paint event to draw video frame with rounded corners and optional borders."""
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
            """Draw a rounded border with the specified Qt color."""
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
        """Handle resize event and emit sizeChanged signal."""
        super().resizeEvent(e)
        self.sizeChanged.emit(self.size())

    def closeEvent(self, e):
        """Handle close event to stop the camera thread cleanly."""
        if self.th.isRunning():
            self.th.stop()
            self.th.wait()
        super().closeEvent(e)

    def setAlpha(self, alpha):
        """Set the alpha blending factor for heatmap overlay."""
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
        """Clear the screenshot border after a delay."""
        self.taking_screenshot = False
        self.update()
