import cv2
import time
from djitellopy import Tello

# ---------------------------------------------------------------
# Leave this section unchanged
# ---------------------------------------------------------------
tello = Tello()


class IgnoreKeepalive(list):
    """The expansion module sends 'unknown command: keepalive' on its own.
    These messages would be taken as answers to our commands, so drop them."""
    def append(self, data):
        if b"keepalive" not in data:
            super().append(data)


tello.get_own_udp_object()['responses'] = IgnoreKeepalive()

tello.connect()

print("Battery:", tello.get_battery(), "%")

tello.streamon()
frame_read = tello.get_frame_read()


def show(cmd):
    """Send a command to the display / top LED (Tello Talent only).
    Example: show("mled s r A")  -> red letter A on the display
    """
    answer = tello.send_command_with_return("EXT " + cmd)
    print("Display:", answer)


def front_distance():
    """Distance to the front in mm (8192 = nothing in range)."""
    answer = tello.send_command_with_return("EXT tof?")   # e.g. "tof 481"
    return int(answer.split()[-1])


# 8 x 8 display: 64 characters, row by row
# r = red, b = blue, p = purple, 0 = off
ARROW_UP = ("000rr000"
            "00rrrr00"
            "0rrrrrr0"
            "rrrrrrrr"
            "000rr000"
            "000rr000"
            "000rr000"
            "000rr000")

# Show your team name when the program starts (letters A-Z, 0-9, no spaces)
show("mled l b 1.5 TEAM-NAME")

# ---------------------------------------------------------------
# Main loop: click on the video window, then press a key
# ---------------------------------------------------------------
while True:
    img = frame_read.frame
    cv2.imshow("drone", img)

    key = cv2.waitKey(1) & 0xFF

    if key == ord("q"):          # q = land and quit
        break

    elif key == ord("t"):        # t = take off
        tello.takeoff()

    # ---- Here you can freely modify and expand ;-) ----

    elif key == ord("w"):        # w = forward 30 cm
        tello.move_forward(30)

    elif key == ord("s"):        # s = back 30 cm
        tello.move_back(30)

    elif key == ord("1"):        # 1 = heart on the display
        show("mled s r heart")

    elif key == ord("2"):        # 2 = arrow on the display
        show("mled g " + ARROW_UP)

    elif key == ord("0"):        # 0 = display off
        show("mled g 0")

    elif key == ord("3"):        # 3 = print front distance
        print("Front distance:", front_distance(), "mm")

    # ---------------------------------------------------


# ---------------------------------------------------------------
# Leave this section unchanged
# ---------------------------------------------------------------
if tello.is_flying:              # land only if the drone is in the air
    tello.land()

frame_read.stop()                # stop reading video first
time.sleep(0.5)

cv2.destroyAllWindows()
for i in range(10):              # Linux needs a few waitKey calls to close the window
    cv2.waitKey(1)

tello.end()                      # switches off the video stream and closes the connection
