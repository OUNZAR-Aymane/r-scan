import cv2
import time
import threading
import numpy as np
from collections import deque
from scipy.interpolate import RectBivariateSpline
from scipy import signal
from .rcom import createSerialConnection, getAllSensorData
import matplotlib.pyplot as plt

# -----------------------------
# Config
# -----------------------------
SENSOR_RATE_HZ = 1000.0          # 1 kHz
SENSOR_DT = 1.0 / SENSOR_RATE_HZ
GRID_SIZE = (64, 64)             # resolution of the field grid
N_ROWS = 5
N_COLS = 7
DURATION_MS = 100          # run for 10 seconds in main test      
WINDOW = 20        # samples
BUFFER_LEN = 100   # samples
now = time.perf_counter

# -----------------------------
# Sensor simulation setup
# (replace this with your real sensor code)
# -----------------------------
N_SENSORS = 35  # e.g. 5x7 array of sensors


# rolling buffer of (timestamp, values)
sensor_buffer = deque(maxlen=int(SENSOR_RATE_HZ))  # store last 10 seconds of data

running = True

def read_sensor():
    with open("simulation_values\RSCAN_ValeursSimulées_sur100ms_avecBruitDeMesure.txt", "r") as f:
        lines = f.readlines()
    values_per_sensor = np.zeros((N_COLS * N_ROWS, DURATION_MS))  # assuming 100 time points per sensor
    for i, line in enumerate(lines):
        numerical_part = line.split("={")[1].strip()
        values_str = numerical_part.rstrip('}').split(',' )
        values_str = values_str[:-1] + values_str[-1].split('};')[:-1]  # remove first empty element
        sensor_values = [float(v.strip()) for v in values_str]
        values_per_sensor[i] = np.array(sensor_values)
    return values_per_sensor


def extract_targetFrequency_fft(data, sampling_rate=SENSOR_RATE_HZ, target_freq=50):
    # FFT
    fft = np.fft.fft(data)
    freqs = np.fft.fftfreq(len(data), 1/sampling_rate)
    
    # Find the bin closest to 50Hz
    target_bin = np.argmin(np.abs(freqs - target_freq))     
    
    # Get magnitude at 50Hz
    magnitude = 2 * np.abs(fft[target_bin]) / len(data)

    return magnitude

def sensor_loop():
    t_start = now()
    while running:
        t_process = now() - t_start

        values_per_sensor = read_sensor()
        magnitudes = np.zeros(N_SENSORS)

        start_index = int(t_process * SENSOR_RATE_HZ) % BUFFER_LEN
        idx = (start_index + np.arange(WINDOW)) % BUFFER_LEN

        for i in range(N_SENSORS):
            window = values_per_sensor[i, idx]
            magnitudes[i] = extract_targetFrequency_fft(window)
        sensor_buffer.append(magnitudes)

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
def get_magnitudes_for_frame():
    magnitudes = sensor_buffer[-1] if sensor_buffer else np.zeros(N_SENSORS)
    return magnitudes.reshape(N_ROWS, N_COLS)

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

if __name__ == '__main__':
    data = read_sensor()[0]
    #data = np.array([47553,64221,74604,77683,73158,61472,43769,21781,-2339,-26229,-47553,-64221,-74604,-77683,-73158,-61472,-43769,-21781,2339,26229])
    print(data)
    magnitude = extract_targetFrequency_fft(data)
    print("Magnitude:", magnitude)
    plt.figure()
    plt.plot(data, label='Original')
    plt.legend()
    plt.show()