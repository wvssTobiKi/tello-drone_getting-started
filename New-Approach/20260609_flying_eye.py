# ============================================================
# Tello – Flying Eye
#
# Live image classification using a Teachable Machine model.
# Displays the camera stream with all class probabilities.
# Optionally reacts to recognized classes with drone movements.
#
# Controls:
#   t  → takeoff
#   l  → land
#   q  → quit (lands first if flying)
#
# Requirements:
#   - model.tflite and labels.txt in the same folder as this script
#   - Linux Mint, Python 3, djitellopy, tensorflow, opencv-python
# ============================================================

import cv2
import numpy as np
import tensorflow as tf
import time
import os
from djitellopy import Tello


# ------------------------------
# Configuration
# Adjust these values to tune the behaviour.
# ------------------------------

# Minimum confidence (0.0 – 1.0) required to trigger a movement.
# Higher = fewer false triggers. Start with 0.85, lower if nothing fires.
CONFIDENCE_THRESHOLD = 0.85

# Seconds to wait after a movement before the next one can trigger.
# Prevents the drone from reacting to the same symbol multiple times.
COOLDOWN_TIME = 4.0

# Path to the TFLite model and labels file.
# If they are in the same folder as this script, no change needed.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "model.tflite")
LABELS_PATH = os.path.join(BASE_DIR, "labels.txt")


# ------------------------------
# *** EXTEND HERE ***
#
# Map class names to drone actions.
# Each entry: "CLASS_NAME": lambda: tello.some_command()
#
# The class name must exactly match a label in your labels.txt file.
# The action is only triggered when:
#   - the drone is flying
#   - confidence >= CONFIDENCE_THRESHOLD
#   - cooldown time has passed since the last action
#
# To add a new action:
#   1. Train a new class in Teachable Machine (e.g. "LEFT")
#   2. Export and replace model.tflite + labels.txt
#   3. Uncomment or add a line below
#
# Available movement commands (distance in cm, 20–500):
#   tello.move_up(20)        tello.move_down(20)
#   tello.move_left(20)      tello.move_right(20)
#   tello.move_forward(20)   tello.move_back(20)
#   tello.flip_forward()     tello.flip_back()
#   tello.flip_left()        tello.flip_right()
#   tello.rotate_clockwise(90)
# ------------------------------

def build_actions(tello):
    return {
        "UP":   lambda: tello.move_up(20),
        "DOWN": lambda: tello.move_down(20),
        # "LEFT":    lambda: tello.move_left(20),    # ← uncomment to enable
        # "RIGHT":   lambda: tello.move_right(20),   # ← uncomment to enable
        # "FORWARD": lambda: tello.move_forward(20), # ← uncomment to enable
        # "FLIP":    lambda: tello.flip_forward(),   # ← uncomment to enable
    }


# ------------------------------
# Connect to drone
# ------------------------------

tello = Tello()
tello.connect()
print(f"Battery: {tello.get_battery()}%")

try:
    tello.streamoff()
except:
    pass

tello.streamon()
frame_read = tello.get_frame_read()

# Wait for the first valid frame
print("Waiting for camera stream", end="", flush=True)
while frame_read.frame is None:
    print(".", end="", flush=True)
    time.sleep(0.1)
print(" ready!")


# ------------------------------
# Load model and labels
# ------------------------------

interpreter = tf.lite.Interpreter(model_path=MODEL_PATH)
interpreter.allocate_tensors()
input_details  = interpreter.get_input_details()
output_details = interpreter.get_output_details()

with open(LABELS_PATH, "r", encoding="utf-8") as f:
    labels = [line.strip().split(" ", 1)[1] for line in f.readlines()]

print(f"Loaded classes: {labels}")

actions = build_actions(tello)


# ------------------------------
# Main loop
# ------------------------------

is_flying      = False
last_action_time = 0.0

cv2.namedWindow("Flying Eye", cv2.WINDOW_GUI_NORMAL)
print("\nControls: t=takeoff  l=land  q=quit\n")

while True:

    img = frame_read.frame
    if img is None:
        time.sleep(0.05)
        continue

    # --- Preprocessing ---
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    img_resized = cv2.resize(img_rgb, (224, 224))
    x = (img_resized / 255.0).astype(input_details[0]["dtype"])
    x = np.expand_dims(x, axis=0)

    # --- Inference ---
    interpreter.set_tensor(input_details[0]["index"], x)
    interpreter.invoke()
    pred = interpreter.get_tensor(output_details[0]["index"])[0]

    idx        = int(np.argmax(pred))
    best_label = labels[idx]
    best_conf  = float(pred[idx])

    # --- Overlay: best class ---
    display = img.copy()
    status  = "FLYING" if is_flying else "LANDED"
    color_status = (0, 200, 0) if is_flying else (0, 120, 255)

    cv2.putText(display, f"{status}",
                (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 1.0, color_status, 2)

    cv2.putText(display, f"BEST: {best_label} ({best_conf:.2f})",
                (20, 75), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)

    # --- Overlay: all probabilities ---
    for i, label in enumerate(labels):
        prob  = float(pred[i])
        color = (0, 255, 0) if i == idx else (255, 255, 255)
        # Show a small bar next to each probability
        bar_width = int(prob * 150)
        cv2.rectangle(display, (20, 100 + i * 35), (20 + bar_width, 120 + i * 35),
                      color, -1)
        cv2.putText(display, f"{label}: {prob:.2f}",
                    (180, 115 + i * 35), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

    # --- Hint bar ---
    hint = "t=takeoff  l=land  q=quit"
    cv2.putText(display, hint,
                (20, display.shape[0] - 15),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

    cv2.imshow("Flying Eye", display)

    # --- Keyboard input ---
    key = cv2.waitKey(1) & 0xFF

    if key == ord("t") and not is_flying:
        print("Takeoff")
        tello.takeoff()
        is_flying = True

    elif key == ord("l") and is_flying:
        print("Landing")
        tello.land()
        is_flying = False

    elif key == ord("q"):
        if is_flying:
            print("Landing before quit...")
            tello.land()
        break

    # --- Trigger flight action ---
    current_time = time.time()

    if (is_flying
            and best_conf >= CONFIDENCE_THRESHOLD
            and (current_time - last_action_time) >= COOLDOWN_TIME
            and best_label in actions):

        print(f"Detected {best_label} ({best_conf:.2f}) → executing action")
        actions[best_label]()
        last_action_time = current_time


# ------------------------------
# Cleanup
# ------------------------------

tello.streamoff()
cv2.destroyAllWindows()
tello.end()
