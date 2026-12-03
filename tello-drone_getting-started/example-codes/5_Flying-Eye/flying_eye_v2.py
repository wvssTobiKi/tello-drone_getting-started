# ============================================================
# Tello – Flying Eye (version 2)
#
# Live image classification with a Teachable Machine model.
# Shows the camera stream with all class probabilities and can
# react to recognised classes with drone movements and the display.
#
# New in version 2:
#   - FLIGHT_ENABLED: test everything on the table without flying
#   - Distance trigger: only classify when a card is held in front
#     of the drone (uses the distance sensor on the display module)
#   - Result is shown on the 8x8 display
#   - Same image preparation as Teachable Machine (square crop, -1..1)
#   - Filter for "unknown command: keepalive" and a clean exit
#
# Controls:
#   t  → takeoff (only if FLIGHT_ENABLED = True)
#   l  → land
#   q  → quit (lands first if flying)
#
# Requirements:
#   - model.tflite (or model_unquant.tflite) and labels.txt in the same folder
#     as this script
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

# False = test on the table: nothing flies, actions are only printed.
# True  = takeoff with "t" is allowed and actions are executed.
FLIGHT_ENABLED = False

# Minimum confidence (0.0 – 1.0) required to trigger an action.
# Below this value the display shows a purple "?".
# Higher = fewer wrong reactions, lower = fewer "?". Try 0.65 to 0.9.
CONFIDENCE_THRESHOLD = 0.75

# Seconds to wait after an action before the next one can trigger
# (only used without distance trigger).
COOLDOWN_TIME = 4.0

# Distance trigger: classify only when a card is held in front of the drone.
# False = classify every camera picture (like version 1).
USE_DISTANCE_TRIGGER = True
TRIGGER_MIN_MM = 400        # card must be at least 40 cm away ...
TRIGGER_MAX_MM = 700        # ... and at most 70 cm away
RELEASE_MM = 850            # card must go further than 85 cm before the next trigger
                            # (or show a different card: then the drone decides again)
STABLE_READINGS = 3         # number of measurements in a row inside the range
DISTANCE_INTERVAL = 0.3     # seconds between two distance measurements
FRAMES_TO_AVERAGE = 5       # camera pictures averaged for one decision

# Show the recognised class on the 8x8 display.
DISPLAY_FEEDBACK = True

# Path to the TFLite model and labels file.
# If they are in the same folder as this script, no change needed.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Teachable Machine names the file "model_unquant.tflite" (Floating point)
# or "model.tflite" (Quantized) – both work, the script looks for both.
MODEL_PATH = os.path.join(BASE_DIR, "model.tflite")
if not os.path.exists(MODEL_PATH):
    MODEL_PATH = os.path.join(BASE_DIR, "model_unquant.tflite")
LABELS_PATH = os.path.join(BASE_DIR, "labels.txt")


# ------------------------------
# *** EXTEND HERE (1/2) ***
#
# Map class names to drone actions.
# Each entry: "CLASS_NAME": lambda: tello.some_command()
#
# The class name must exactly match a label in your labels.txt file.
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
# *** EXTEND HERE (2/2) ***
#
# What the 8x8 display shows for each class.
# A picture: 64 characters, row by row (r = red, b = blue, p = purple, 0 = off)
# A single character: "s r A" = letter A in red
# Classes without an entry show a purple "?".
# ------------------------------

ARROW_UP = ("000bb000"
            "00bbbb00"
            "0bbbbbb0"
            "bbbbbbbb"
            "000bb000"
            "000bb000"
            "000bb000"
            "000bb000")

ARROW_DOWN = ("000rr000"
              "000rr000"
              "000rr000"
              "000rr000"
              "rrrrrrrr"
              "0rrrrrr0"
              "00rrrr00"
              "000rr000")

DISPLAY_FOR_CLASS = {
    "UP":   "g " + ARROW_UP,
    "DOWN": "g " + ARROW_DOWN,
    "NONE": "g 0",               # display off
}


# ------------------------------
# Connect to drone
# (leave this section unchanged)
# ------------------------------

tello = Tello()


class IgnoreKeepalive(list):
    """The display module sends 'unknown command: keepalive' on its own.
    These messages would be taken as answers to our commands, so drop them."""
    def append(self, data):
        if b"keepalive" not in data:
            super().append(data)


tello.get_own_udp_object()['responses'] = IgnoreKeepalive()
tello.connect()
print(f"Battery: {tello.get_battery()}%")
print("FLIGHT_ENABLED =", FLIGHT_ENABLED, " USE_DISTANCE_TRIGGER =", USE_DISTANCE_TRIGGER)

try:
    tello.streamoff()
except Exception:
    pass

tello.streamon()
frame_read = tello.get_frame_read()

print("Waiting for camera stream", end="", flush=True)
while frame_read.frame is None:
    print(".", end="", flush=True)
    time.sleep(0.1)
print(" ready!")


def show(cmd):
    """Send a command to the 8x8 display / top LED."""
    if DISPLAY_FEEDBACK:
        tello.send_command_with_return("EXT mled " + cmd, timeout=2)


def front_distance():
    """Distance to the front in mm, 8192 = nothing in range, None = no answer."""
    answer = tello.send_command_with_return("EXT tof?", timeout=1)   # e.g. "tof 481"
    try:
        return int(answer.split()[-1])
    except (ValueError, IndexError):
        return None


# ------------------------------
# Load model and labels
# ------------------------------

with open(MODEL_PATH, "rb") as f:            # read with Python: works with umlauts in the path
    interpreter = tf.lite.Interpreter(model_content=f.read())
interpreter.allocate_tensors()
input_details  = interpreter.get_input_details()
output_details = interpreter.get_output_details()
INPUT_SIZE = int(input_details[0]["shape"][1])        # usually 224
INPUT_TYPE = input_details[0]["dtype"]

with open(LABELS_PATH, "r", encoding="utf-8") as f:
    labels = [line.strip().split(" ", 1)[1] for line in f if line.strip()]

print(f"Loaded classes: {labels}")

actions = build_actions(tello)


def square_crop(img):
    """Cut the centre square – Teachable Machine also trains on the centre square."""
    h, w = img.shape[:2]
    s = min(h, w)
    y0, x0 = (h - s) // 2, (w - s) // 2
    return img[y0:y0 + s, x0:x0 + s], (x0, y0, s)


def classify(img):
    """Returns the probabilities for all classes."""
    crop, _ = square_crop(img)
    rgb = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb, (INPUT_SIZE, INPUT_SIZE), interpolation=cv2.INTER_AREA)
    if INPUT_TYPE == np.uint8:                         # quantized model: 0..255
        x = resized.astype(np.uint8)
    else:                                              # floating point model: -1..1
        x = (resized.astype(np.float32) / 127.5) - 1
    x = np.expand_dims(x, axis=0)
    interpreter.set_tensor(input_details[0]["index"], x)
    interpreter.invoke()
    pred = interpreter.get_tensor(output_details[0]["index"])[0].astype(np.float32)
    if INPUT_TYPE == np.uint8:
        pred = pred / 255.0
    return pred


def react(label, conf):
    """Display and (if allowed) drone action for a recognised class."""
    show(DISPLAY_FOR_CLASS.get(label, "s p ?"))
    if label not in actions:
        return
    if FLIGHT_ENABLED and tello.is_flying:
        print(f"Detected {label} ({conf:.2f}) → executing action")
        actions[label]()
    else:
        print(f"Detected {label} ({conf:.2f}) → action skipped (not flying)")


# ------------------------------
# Main loop
# (leave this section unchanged)
# ------------------------------

last_action_time = 0.0
last_distance_time = 0.0
distance = None
stable = 0
armed = True
decision_text = ""
last_label = None           # class of the last sure decision
change_count = 0            # readings in a row that show a different card

cv2.namedWindow("Flying Eye", cv2.WINDOW_GUI_NORMAL)
print("\nControls: t=takeoff  l=land  q=quit\n")
show("g 0")

try:
    while True:

        img = frame_read.frame
        if img is None:
            time.sleep(0.05)
            continue

        pred = classify(img)
        idx        = int(np.argmax(pred))
        best_label = labels[idx]
        best_conf  = float(pred[idx])
        now = time.time()

        # --- Trigger ---
        if USE_DISTANCE_TRIGGER:
            if now - last_distance_time >= DISTANCE_INTERVAL:
                last_distance_time = now
                distance = front_distance()

                if distance is not None:
                    if not armed and distance > RELEASE_MM:
                        armed = True                       # card removed: ready again
                        change_count = 0
                        show("g 0")
                    elif not armed:
                        # Card swapped in front of the drone? Then decide again.
                        if (TRIGGER_MIN_MM <= distance <= TRIGGER_MAX_MM
                                and best_conf >= CONFIDENCE_THRESHOLD
                                and best_label != last_label):
                            change_count += 1
                        else:
                            change_count = 0
                        if change_count >= STABLE_READINGS:
                            armed = True
                            change_count = 0
                            stable = STABLE_READINGS - 1   # decide right away
                    if armed and TRIGGER_MIN_MM <= distance <= TRIGGER_MAX_MM:
                        stable += 1
                    else:
                        stable = 0

                if armed and stable >= STABLE_READINGS:
                    # Average several pictures for a calm decision
                    preds = [pred]
                    while len(preds) < FRAMES_TO_AVERAGE:
                        time.sleep(0.05)
                        preds.append(classify(frame_read.frame))
                    avg = np.mean(preds, axis=0)
                    i = int(np.argmax(avg))
                    if avg[i] >= CONFIDENCE_THRESHOLD:
                        decision_text = f"DECISION: {labels[i]} ({avg[i]:.2f})"
                        print(decision_text)
                        react(labels[i], float(avg[i]))
                        last_label = labels[i]
                    else:
                        # Window, shell and display all say the same: not sure
                        decision_text = (f"NOT SURE: ? (best {labels[i]} {avg[i]:.2f}"
                                         f" < {CONFIDENCE_THRESHOLD})")
                        print(decision_text)
                        show("s p ?")
                        last_label = None                # next sure picture decides again
                    armed = False
                    stable = 0

        elif (best_conf >= CONFIDENCE_THRESHOLD
              and (now - last_action_time) >= COOLDOWN_TIME):
            react(best_label, best_conf)
            last_action_time = now

        # --- Overlay ---
        display = img.copy()
        _, (x0, y0, s) = square_crop(img)
        cv2.rectangle(display, (x0, y0), (x0 + s - 1, y0 + s - 1), (255, 255, 0), 2)   # what the model sees

        status = "FLYING" if tello.is_flying else ("LANDED" if FLIGHT_ENABLED else "TEST MODE (no flight)")
        cv2.putText(display, status, (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.9,
                    (0, 200, 0) if tello.is_flying else (0, 120, 255), 2)
        cv2.putText(display, f"BEST: {best_label} ({best_conf:.2f})",
                    (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

        for i, label in enumerate(labels):
            prob  = float(pred[i])
            color = (0, 255, 0) if i == idx else (255, 255, 255)
            cv2.rectangle(display, (20, 90 + i * 35), (20 + int(prob * 150), 110 + i * 35), color, -1)
            cv2.putText(display, f"{label}: {prob:.2f}",
                        (180, 105 + i * 35), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

        if USE_DISTANCE_TRIGGER:
            d_text = "no answer" if distance is None else ("free" if distance >= 8192 else f"{distance} mm")
            state = "READY" if armed else "remove card or show another"
            cv2.putText(display, f"Distance: {d_text}  |  {state}  |  {decision_text}",
                        (20, display.shape[0] - 45), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        cv2.putText(display, "t=takeoff  l=land  q=quit",
                    (20, display.shape[0] - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

        cv2.imshow("Flying Eye", display)

        # --- Keyboard input ---
        key = cv2.waitKey(1) & 0xFF

        if key == ord("t"):
            if FLIGHT_ENABLED and not tello.is_flying:
                print("Takeoff")
                tello.takeoff()
            elif not FLIGHT_ENABLED:
                print("Test mode: set FLIGHT_ENABLED = True to fly")

        elif key == ord("l") and tello.is_flying:
            print("Landing")
            tello.land()

        elif key == ord("q"):
            break

finally:
    # ------------------------------
    # Cleanup – runs also after an error
    # ------------------------------
    if tello.is_flying:
        print("Landing before quit...")
        tello.land()
    show("g 0")
    frame_read.stop()
    time.sleep(0.5)
    cv2.destroyAllWindows()
    for i in range(10):          # Linux needs a few waitKey calls to close the window
        cv2.waitKey(1)
    tello.end()
