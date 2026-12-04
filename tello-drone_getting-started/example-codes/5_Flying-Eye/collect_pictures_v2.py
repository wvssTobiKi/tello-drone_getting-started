# ============================================================
# Tello – Collect training data for Teachable Machine (version 2)
#
# New in version 2: square frame shows what the model will see,
# filter for "unknown command: keepalive", clean exit.
#
# Saves photos from the Tello camera stream into folders
# that can be used directly as Teachable Machine training classes.
#
# Controls:
#   u  → save photo for class "UP"
#   d  → save photo for class "DOWN"
#   n  → save photo for class "NONE"
#   q  → quit
#
# Folder structure (created automatically):
#   training_data/
#       UP/
#       DOWN/
#       NONE/
# ============================================================

import cv2
import os
import time
from djitellopy import Tello


# ------------------------------
# *** EXTEND HERE (1/2) ***
# Add or rename classes to match your Teachable Machine project.
# Each class needs a folder and a keyboard shortcut (see step 2/2 below).
#
# Examples:
#   CLASSES = ["UP", "DOWN", "LEFT", "RIGHT", "NONE"]
#   CLASSES = ["UP", "DOWN", "FLIP", "NONE"]
# ------------------------------

CLASSES = ["UP", "DOWN", "NONE"]


# ------------------------------
# *** EXTEND HERE (2/2) ***
# Map keyboard keys to class names.
# Each entry: ord("key"): "CLASS_NAME"
# The class name must exactly match one entry in CLASSES above.
#
# Examples:
#   ord("l"): "LEFT"
#   ord("r"): "RIGHT"
#   ord("f"): "FLIP"
# ------------------------------

key_to_class = {
    ord("u"): "UP",
    ord("d"): "DOWN",
    ord("n"): "NONE",
    # ord("l"): "LEFT",   # ← uncomment and add "LEFT"  to CLASSES to enable
    # ord("r"): "RIGHT",  # ← uncomment and add "RIGHT" to CLASSES to enable
    # ord("f"): "FLIP",   # ← uncomment and add "FLIP"  to CLASSES to enable
}


# ------------------------------
# Folder where all training images are saved.
# Each class gets its own subfolder inside BASE_DIR.
# You can change this path if you want to save images elsewhere.
# ------------------------------

BASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "training_data")   # next to this script

for cls in CLASSES:
    os.makedirs(os.path.join(BASE_DIR, cls), exist_ok=True)


def count_images(cls):
    """Returns the number of saved images for a given class."""
    folder = os.path.join(BASE_DIR, cls)
    return len([f for f in os.listdir(folder) if f.endswith(".jpg")])


# ------------------------------
# Connect to drone and start video stream
# ------------------------------

tello = Tello()


class IgnoreKeepalive(list):
    """The display module sends 'unknown command: keepalive' on its own - drop it."""
    def append(self, data):
        if b"keepalive" not in data:
            super().append(data)


tello.get_own_udp_object()['responses'] = IgnoreKeepalive()
tello.connect()
print(f"Battery: {tello.get_battery()}%")

try:
    tello.streamoff()
except:
    pass

tello.streamon()
frame_read = tello.get_frame_read()

# Wait for the first valid frame before opening the window
# (the stream needs a moment to initialize)
print("Waiting for camera stream", end="", flush=True)
while frame_read.frame is None:
    print(".", end="", flush=True)
    time.sleep(0.1)
print(" ready!")

# Open window without the OpenCV toolbar (cleaner look for students)
cv2.namedWindow("Tello – Collect training data", cv2.WINDOW_GUI_NORMAL)

print("\n=== Collect training data ===")
for k, cls in key_to_class.items():
    print(f"  {chr(k)} = photo for {cls}")
print("  q = quit")
print("Recommendation: at least 40 photos per class")
print("Keep the card inside the turquoise square, vary distance, angle and light.\n")


# ------------------------------
# Main loop
# ------------------------------

while True:
    img = frame_read.frame
    if img is None:
        time.sleep(0.05)
        continue

    # Show photo counter for each class
    display = img.copy()

    # Teachable Machine only uses the centre square of each photo.
    # Keep your card inside this frame!
    h, w = img.shape[:2]
    sq = min(h, w)
    x0, y0 = (w - sq) // 2, (h - sq) // 2
    cv2.rectangle(display, (x0, y0), (x0 + sq - 1, y0 + sq - 1), (255, 255, 0), 2)

    y = 35
    for cls in CLASSES:
        cv2.putText(display, f"{cls}: {count_images(cls)} photos",
                    (20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        y += 30

    # Build hint bar dynamically from key_to_class – updates automatically when you add new keys
    hint = "  ".join([f"{chr(k)}={cls}" for k, cls in key_to_class.items()]) + "  q=quit"
    cv2.putText(display, hint,
                (20, display.shape[0] - 15),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

    cv2.imshow("Tello – Collect training data", display)

    key = cv2.waitKey(1) & 0xFF

    if key == ord("q"):
        break

    elif key in key_to_class:
        cls = key_to_class[key]
        count = count_images(cls)
        filename = os.path.join(BASE_DIR, cls, f"{cls}_{count+1:04d}.jpg")
        # cv2.imwrite fails silently on Windows if the path contains
        # umlauts (ä, ö, ü ...). Encoding in OpenCV and writing with Python works everywhere.
        ok, jpg = cv2.imencode(".jpg", img)
        try:
            if not ok:
                raise OSError("picture could not be encoded")
            with open(filename, "wb") as f:
                f.write(jpg.tobytes())
            print(f"  Saved: {filename}")
        except OSError as e:
            print(f"  ERROR – photo NOT saved ({e})")


# ------------------------------
# Cleanup
# ------------------------------

frame_read.stop()                # stop reading video first
time.sleep(0.5)
cv2.destroyAllWindows()
for i in range(10):              # Linux needs a few waitKey calls to close the window
    cv2.waitKey(1)
tello.end()

print("\n=== Summary ===")
for cls in CLASSES:
    print(f"  {cls}: {count_images(cls)} photos")
print(f"\nFolder: {os.path.abspath(BASE_DIR)}")