import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import RectBivariateSpline
import pandas as pd

# --- Lecture des données ---
L = [[64221,86216,112367,124843,102254,93134,142705],
    [244399,389919,216741,135462,239058,511271,470820],
    [410144,192705,466312,963525,713525,316312,226025],
    [847644,870820,886271,264058,178971,428279,839919],
    [438844,192705,113488,177254,220432,181117,119305]]

L = L[::-1]  # Inverser les lignes pour correspondre à l'axe Y croissant
# Grille régulière
x = np.linspace(1, 7, 7)   # 7 points en X
y = np.linspace(1, 5, 5)   # 5 points en Y
X, Y = np.meshgrid(x, y)

# --- Création de l'interpolateur cubique ---
interp_spline = RectBivariateSpline(y, x, L, kx=3, ky=3)  
# kx, ky = degré du spline (3 = cubique)

# --- Points d'interpolation plus fins ---
x_new = np.linspace(1, 7, 70)
y_new = np.linspace(1, 5, 50)
Z_new = interp_spline(y_new, x_new)

# --- Visualisation ---
#plt.figure(figsize=(6.4, 4.8), dpi=100)
#plt.pcolormesh(x_new, y_new, Z_new, shading='auto', cmap='viridis')
#plt.colorbar(label="Valeur interpolée", aspect = 50)
#plt.legend()
#plt.title("Interpolation cubique 2D (RectBivariateSpline)")
#plt.xlabel("X")
#plt.ylabel("Y")
fig, ax = plt.subplots(figsize=(6.4, 4.8), dpi=100)
ax.pcolormesh(x_new, y_new, Z_new, shading='auto', cmap='viridis')
ax.axis('off')
plt.savefig("interpolation/interpolation_cubique_2D.png", transparent=True, dpi=300, bbox_inches='tight',pad_inches=0)
plt.close()
