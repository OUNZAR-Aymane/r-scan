import cv2
import numpy as np

# Loading our images
# Background/Input image
def overlay_images(background, overlay_path, alpha=0.5):
    h, w = background.shape[:2]
    overlay_image = cv2.imread(overlay_path)
    # Resize the overlay image to match the bg image dimensions
    overlay_image = cv2.resize(overlay_image, (w, h))

    # Create a new np array
    shapes = np.zeros_like(background, np.uint8)

    # Put the overlay at the bottom-right corner
    shapes = overlay_image

    # Change this into bool to use it as mask
    mask = shapes.astype(bool)

    # We'll create a loop to change the alpha
    # value i.e transparency of the overlay

    # Create a copy of the image to work with
    bg_img = background.copy()
    # Create the overlay
    bg_img[mask] = cv2.addWeighted(bg_img, 1 - alpha, shapes,
                                alpha, 0)[mask]

    return bg_img