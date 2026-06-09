# ============================================================
# Tello + Teachable Machine (TensorFlow Lite)
# Live camera classification + simple flight reactions
#
# Behavior:
# - If the model detects "UP" with high confidence, the drone moves up 20 cm.
# - If the model detects "DOWN" with high confidence, the drone moves down 20 cm.
# - After triggering a movement, the program waits for a short cooldown time
#   to avoid repeated triggers from the same symbol.
#
# Controls:
# - Press "t" to take off
# - Press "l" to land
# - Press "q" to quit the program (will land first if flying)
# ============================================================

# ------------------------------q
# Import required libraries
# ------------------------------

import cv2                    # OpenCV for video display and image conversion
import numpy as np            # NumPy for tensor preparation
import tensorflow as tf       # TensorFlow Lite interpreter
import time                   # For cooldown timing
from djitellopy import Tello  # Drone communication


# ------------------------------
# 1) Connect to the drone and start video stream
# ------------------------------

tello = Tello()
tello.connect()
print("Battery level:", tello.get_battery())

# If the stream was previously active and not properly closed,
# turning it off first prevents common streaming errors.
try:
    tello.streamoff()
except:
    pass

tello.streamon()
frame_read = tello.get_frame_read()


# ------------------------------
# 2) Load the TensorFlow Lite model and labels
# ------------------------------

interpreter = tf.lite.Interpreter(model_path="model.tflite")
interpreter.allocate_tensors()

input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

# Teachable Machine labels are often stored like:
# "0 UP", "1 DOWN", "2 NONE"
# We remove the numeric prefix so comparisons become: "UP", "DOWN", "NONE".
with open("labels.txt", "r", encoding="utf-8") as f:
    labels = [line.strip().split(" ", 1)[1] for line in f.readlines()]

print("Loaded classes:", labels)


# ------------------------------
# 3) Parameters (easy to tune)
# ------------------------------

confidence_threshold = 0.85  # Minimum probability required to trigger a movement
cooldown_time = 4.0          # Seconds to wait after a movement (prevents double triggers)

# A simple state variable to ensure we only move when the drone is flying
is_flying = False

# Timestamp of last triggered action (used for cooldown)
last_action_time = 0.0


# ------------------------------
# 4) Main loop: show video + classify + react
# ------------------------------

print("Controls: t=takeoff, l=land, q=quit")

while True:

    # Get current frame from drone camera
    img = frame_read.frame
    if img is None:
        time.sleep(0.05)
        continue

    # ------------------------------
    # Preprocessing for the model
    # ------------------------------

    # Convert BGR (OpenCV default) to RGB (expected by most TM models)
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    # Resize to the input resolution used by Teachable Machine (typically 224x224)
    img_224 = cv2.resize(img_rgb, (224, 224))

    # Normalize to [0..1] and cast to the dtype expected by the model (usually float32)
    x = (img_224 / 255.0).astype(input_details[0]["dtype"])

    # Add batch dimension: (1, 224, 224, 3)
    x = np.expand_dims(x, axis=0)

    # ------------------------------
    # Run inference
    # ------------------------------

    interpreter.set_tensor(input_details[0]["index"], x)
    interpreter.invoke()
    pred = interpreter.get_tensor(output_details[0]["index"])[0]

    # Best class (highest probability)
    idx = int(np.argmax(pred))
    best_label = labels[idx]
    best_conf = float(pred[idx])

    # ------------------------------
    # Overlay text: best class + all probabilities
    # ------------------------------

    cv2.putText(
        img,
        f"BEST: {best_label} ({best_conf:.2f})",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 0),
        2
    )

    start_y = 80
    for i, label in enumerate(labels):
        prob = float(pred[i])
        text = f"{label}: {prob:.2f}"
        color = (0, 255, 0) if i == idx else (255, 255, 255)
        cv2.putText(img, text, (20, start_y + i * 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

    cv2.imshow("Tello + Teachable Machine (TFLite)", img)

    # ------------------------------
    # Read keyboard input (OpenCV window must be focused)
    # ------------------------------

    key = cv2.waitKey(1) & 0xFF

    # Takeoff
    if key == ord("t") and not is_flying:
        print("Takeoff")
        tello.takeoff()
        is_flying = True

    # Land
    elif key == ord("l") and is_flying:
        print("Landing")
        tello.land()
        is_flying = False

    # Quit program (land first for safety)
    elif key == ord("q"):
        if is_flying:
            print("Landing before quit...")
            tello.land()
            is_flying = False
        break

    # ------------------------------
    # Trigger flight actions based on recognition (with cooldown)
    # ------------------------------

    current_time = time.time()

    # Only move if:
    # - drone is flying
    # - confidence is high enough
    # - cooldown time has passed since the last action
    if is_flying and best_conf >= confidence_threshold and (current_time - last_action_time) >= cooldown_time:

        if best_label == "UP":
            print("Detected UP -> move up 20 cm")
            tello.move_up(20)
            last_action_time = current_time

        elif best_label == "DOWN":
            print("Detected DOWN -> move down 20 cm")
            tello.move_down(20)
            last_action_time = current_time


# ------------------------------
# 5) Cleanup
# ------------------------------

tello.streamoff()
cv2.destroyAllWindows()
tello.end()