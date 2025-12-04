import cv2
import time
import threading
import numpy as np
from collections import deque
from scipy.interpolate import RectBivariateSpline
from .rcom import createSerialConnection, getAllSensorData
# -----------------------------
# Config
# -----------------------------
SENSOR_RATE_HZ = 1000.0          # 1 kHz
SENSOR_DT = 1.0 / SENSOR_RATE_HZ
BUFFER_SECONDS = 5.0             # keep last 5 s of sensor data
WINDOW_SECONDS = 0.03            # use last 30 ms of data for each frame
GRID_SIZE = (64, 64)             # resolution of the field grid
N_ROWS = 5
N_COLS = 7

now = time.perf_counter

# -----------------------------
# Sensor simulation setup
# (replace this with your real sensor code)
# -----------------------------
N_SENSORS = 35  # e.g. 5x7 array of sensors


# rolling buffer of (timestamp, values)
sensor_buffer = deque(maxlen=int(SENSOR_RATE_HZ * BUFFER_SECONDS))

running = True

"""
def read_sensor():
    raw = np.random.rand(N_ROWS * N_COLS)  # placeholder
    return raw.reshape(N_ROWS, N_COLS)     # shape (5, 7)
"""

def sensor_loop():
    next_time = now()
    while running:
        ts = now()
        values_matrix = sensor_data_matrix()   # shape (5, 7)
        sensor_buffer.append((ts, values_matrix))

        next_time += SENSOR_DT
        sleep_time = next_time - now()
        if sleep_time > 0:
            time.sleep(sleep_time)
        else:
            next_time = now()

def sensor_data_matrix():
    ser = createSerialConnection("Périphérique série USB", baud=115200, timeout=5)
    data = np.array(getAllSensorData(ser)[0][-1])  # Get first measurement
    #print(data)
    #mean_per_cell = data.mean(axis=0)
    #print(mean_per_cell)
    return np.array(data).reshape(N_ROWS, N_COLS)


# -----------------------------
# Sensor processing utilities
# -----------------------------
def get_samples_for_frame(t_frame, window=WINDOW_SECONDS):
    t_start = t_frame - window
    samples = [vals for (t, vals) in sensor_buffer if t_start <= t <= t_frame]
    return samples

def compute_field_matrix(samples):
    """
    samples: list of arrays with shape (5, 7)
    returns: average over time, shape (5, 7)
    """
    if not samples:
        return None
    arr = np.stack(samples, axis=0)  # shape (M, 5, 7)
    return arr.mean(axis=0)         # shape (5, 7)

# Define coordinate axes for the 5×7 grid
ys = np.linspace(0.0, 1.0, N_ROWS)  # 5 points in Y
xs = np.linspace(0.0, 1.0, N_COLS)  # 7 points in X

def interpolate_field_matrix(L, out_h=64, out_w=64, kx=3, ky=3):
    """
    L: 2D array (5, 7) of sensor values
    Returns: 2D interpolated grid (out_h, out_w)
    """
    if L is None:
        return None

    # Create spline interpolator on the coarse grid
    interp_spline = RectBivariateSpline(ys, xs, L, kx=kx, ky=ky)

    # Finer grid
    y_new = np.linspace(ys[0], ys[-1], out_h)
    x_new = np.linspace(xs[0], xs[-1], out_w)

    Z_new = interp_spline(y_new, x_new)  # shape (out_h, out_w)
    return Z_new


def field_to_colormap(field_grid, vmin=None, vmax=None):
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


def overlay_heatmap_on_frame(frame, heatmap, alpha=0.5):
    """
    Alpha-blend a heatmap (BGR) on top of frame (BGR).
    """
    if heatmap is None:
        return frame

    h, w = frame.shape[:2]
    heatmap_resized = cv2.resize(heatmap, (w, h))

    blended = cv2.addWeighted(heatmap_resized, alpha, frame, 1 - alpha, 0)
    return blended

