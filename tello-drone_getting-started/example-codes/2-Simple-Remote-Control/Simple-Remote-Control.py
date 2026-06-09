import cv2
import time
from djitellopy import Tello

tello = Tello()
tello.connect()

print("Battery:", tello.get_battery())

tello.streamon()
frame_read = tello.get_frame_read()

speed = 100

while True:
    img = frame_read.frame
    cv2.imshow("drone", img)

    key = cv2.waitKey(1) & 0xFF

    lr = fb = ud = yaw = 0

    if key == ord("q"):
        tello.land()
        break
    elif key == ord("t"):
        tello.takeoff()


tello.streamoff()
cv2.destroyAllWindows()
tello.end()
