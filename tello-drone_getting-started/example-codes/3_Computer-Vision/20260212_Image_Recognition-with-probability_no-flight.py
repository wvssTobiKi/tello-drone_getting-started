# ============================================================
# Tello + Teachable Machine (TensorFlow Lite)
# Display live camera image and all class probabilities
# No drone movement – only classification and visualization
# ============================================================

# ------------------------------
# Import required libraries
# ------------------------------

# OpenCV for image processing and window display
import cv2

# NumPy for numerical operations and tensor preparation
import numpy as np

# TensorFlow Lite interpreter for running the trained model
import tensorflow as tf

# Time module (optional, can be used for delays if needed)
import time

# djitellopy for communicating with the DJI Tello drone
from djitellopy import Tello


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

# Start the video stream
tello.streamon()

# Get the frame reader object (used to access camera frames)
frame_read = tello.get_frame_read()


# ------------------------------
# 2) Load the TensorFlow Lite model
# ------------------------------

# Load the exported Teachable Machine TFLite model
interpreter = tf.lite.Interpreter(model_path="model.tflite")

# Allocate memory for input and output tensors
interpreter.allocate_tensors()

# Get input and output tensor details
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

# Load labels and remove the numeric prefix (e.g., "0 UP" → "UP")
with open("labels.txt", "r", encoding="utf-8") as f:
    labels = [line.strip().split(" ", 1)[1] for line in f.readlines()]

print("Loaded classes:", labels)


# ------------------------------
# 3) Main loop: capture frames and classify
# ------------------------------

while True:

    # Get current frame from drone camera
    img = frame_read.frame

    # If no frame is available yet, wait briefly
    if img is None:
        time.sleep(0.05)
        continue

    # ------------------------------
    # Preprocessing for the model
    # ------------------------------

    # Convert BGR (OpenCV default) to RGB (expected by most TM models)
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    # Resize to model input size (typically 224x224)
    img_224 = cv2.resize(img_rgb, (224, 224))

    # Normalize pixel values from [0..255] to [0..1]
    x = (img_224 / 255.0).astype(input_details[0]["dtype"])

    # Add batch dimension → shape becomes (1, 224, 224, 3)
    x = np.expand_dims(x, axis=0)

    # ------------------------------
    # Run inference
    # ------------------------------

    interpreter.set_tensor(input_details[0]["index"], x)
    interpreter.invoke()

    # Retrieve prediction vector
    pred = interpreter.get_tensor(output_details[0]["index"])[0]

    # Determine the class with highest probability
    idx = int(np.argmax(pred))
    best_label = labels[idx]
    best_conf = float(pred[idx])


    # ------------------------------
    # Draw results onto image
    # ------------------------------

    # Display best class at the top
    cv2.putText(
        img,
        f"BEST: {best_label} ({best_conf:.2f})",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 0),   # green
        2
    )

    # Display all class probabilities
    start_y = 80

    for i, label in enumerate(labels):
        prob = float(pred[i])
        text = f"{label}: {prob:.2f}"

        # Highlight the highest probability class
        if i == idx:
            color = (0, 255, 0)
        else:
            color = (255, 255, 255)

        cv2.putText(
            img,
            text,
            (20, start_y + i * 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            color,
            2
        )

    # Show annotated frame
    cv2.imshow("Tello + Teachable Machine (TFLite)", img)

    # Exit loop if user presses 'q'
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break


# ------------------------------
# 4) Cleanup
# ------------------------------

tello.streamoff()
cv2.destroyAllWindows()
tello.end()
