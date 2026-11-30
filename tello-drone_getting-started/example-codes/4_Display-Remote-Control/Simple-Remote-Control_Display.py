import cv2
import time
from djitellopy import Tello

# ---------------------------------------------------------------
# Leave this section unchanged
# ---------------------------------------------------------------
tello = Tello()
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
        tello.land()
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

    # ---------------------------------------------------


# ---------------------------------------------------------------
# Leave this section unchanged
# ---------------------------------------------------------------
tello.streamoff()
cv2.destroyAllWindows()
tello.end()
