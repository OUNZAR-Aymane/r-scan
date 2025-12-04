import threading
import cv2
import sys
import os
import datetime
from PySide6.QtWidgets import  QWidget, QLabel, QApplication, QSizePolicy
from PySide6.QtCore import QThread, Qt, Signal, Slot, QSize, QRectF
from PySide6.QtGui import QImage, QPixmap, QPainterPath, QPixmap, QPainter, QPen
from ..util.synchronization import overlay_heatmap_on_frame, sensor_data_matrix, sensor_loop, get_samples_for_frame, compute_field_matrix, interpolate_field_matrix, field_to_colormap, WINDOW_SECONDS, GRID_SIZE, now

#from util.overlay import overlay_images

class Thread(QThread):
    changePixmap = Signal(QImage)

    def __init__(self, saveVideo=False):
        super().__init__()
        self.size = QSize()
        self.saveVideo = saveVideo
        self.alpha = 0.5

    
    @Slot(QSize)
    def setTargetSize(self, size: QSize):
            self.size = size

    def run(self):
        #sensor_thread = threading.Thread(target=sensor_loop, daemon=True)
        #sensor_thread.start()
        
        self.isRunning=True
        cap = cv2.VideoCapture(0)

        def videoWriter(cap):
            frame_width = int(cap.get(3))
            frame_height = int(cap.get(4))
            fps = cap.get(cv2.CAP_PROP_FPS) if cap.get(cv2.CAP_PROP_FPS) > 0 else 30.0
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            video_dir = os.path.abspath("video_clips")
            os.makedirs(video_dir, exist_ok=True)
            filename = os.path.join(video_dir, f"{timestamp}.avi")
            out = cv2.VideoWriter(filename, fourcc, fps, (frame_width, frame_height))
            return out
        
        out = None

        while self.isRunning:
            ret, frame = cap.read()
            sensor_vals = sensor_data_matrix()
            print(sensor_vals)
            if ret:
                if self.saveVideo:
                    if out is not None and out.isOpened():
                        out.write(frame)
                        #print('frame written')
                    else:
                        out = videoWriter(cap)
                        #print(out.isOpened())
                        #print('===== out is opened =====')
                        out.write(frame)
                        #print('frame written')
                elif out is not None and out.isOpened():
                    out.release()
                    #print('===== out is released =====')
                    out = None
                            # Get relevant sensor samples for this frame
                #frame_ts = now()            
                #samples = get_samples_for_frame(frame_ts, WINDOW_SECONDS)
                
                field_grid = interpolate_field_matrix(sensor_vals, GRID_SIZE[0], GRID_SIZE[1])
                heatmap = field_to_colormap(field_grid)
                # Overlay
                blended = overlay_heatmap_on_frame(frame, heatmap, alpha=self.alpha)

                # https://stackoverflow.com/a/55468544/6622587
                #rgbImage = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                rgbImage = cv2.cvtColor(blended, cv2.COLOR_BGR2RGB)
                #rgbImage = overlay_images(background=rgbImage, overlay_path='interpolation\interpolation_cubique_2D.png', alpha=self.alpha)
                h, w, ch = rgbImage.shape
                bytesPerLine = ch * w
                convertToQtFormat = QImage(rgbImage.data, w, h, bytesPerLine, QImage.Format_RGB888)
                p = convertToQtFormat.scaled(self.size, Qt.KeepAspectRatio)
                self.changePixmap.emit(p)
        if out is not None:
            out.release()
        cap.release()

   
                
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
        self.th = Thread()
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
        
        if self.recording:
            # Draw red border
            border_width = 8  # Adjust thickness as needed
            pen = QPen(Qt.red, border_width)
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



"""
class VideoFrame(QLabel):
    sizeChanged = Signal(QSize)

    def __init__(self):
        super().__init__()
        self.title = 'Video'
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.th = Thread()
        self.sizeChanged.connect(self.th.setTargetSize)
        self.th.changePixmap.connect(self.setImage)
        self.th.start()

    @pyqtSlot(QImage)
    def setImage(self, image):

        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        # rounded clip
        radius = 20  # adjust to taste / match your orange box
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), radius, radius)
        p.setClipPath(path)

        # background (so corners blend with the orange container)
        p.fillRect(self.rect(), self.palette().window())

        pm = QPixmap.fromImage(image)

        p.drawPixmap(pm)

        #update image    
        self.setPixmap(pm) 

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.sizeChanged.emit(self.size())
"""