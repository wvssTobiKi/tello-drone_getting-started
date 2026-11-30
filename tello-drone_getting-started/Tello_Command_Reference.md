# Tello Command Reference

## Start: add your own key

Your starting point is **Simple-Remote-Control.py**: it shows the camera picture and reacts to keys. `t` = take off, `q` = land and quit. Every new key is one more `elif` block inside the loop, directly under the `t` block:

```python
    elif key == ord("w"):        # w = forward 30 cm
        tello.move_forward(30)
```

1. Choose a free key (not `t` or `q`).
2. Copy the two lines, change the key and the command.
3. Save, run, click on the video window, press the key.

## Flight commands

All distances in cm, angles in degrees. The drone must be in the air (`takeoff`) first.

| Command | What it does | Values |
| --- | --- | --- |
| `tello.takeoff()` | Take off and hover | – |
| `tello.land()` | Land | – |
| `tello.move_forward(x)` | Fly forward | 20–500 |
| `tello.move_back(x)` | Fly backward | 20–500 |
| `tello.move_left(x)` | Fly left | 20–500 |
| `tello.move_right(x)` | Fly right | 20–500 |
| `tello.move_up(x)` | Fly up | 20–500 |
| `tello.move_down(x)` | Fly down | 20–500 |
| `tello.rotate_clockwise(x)` | Turn right | 1–360 |
| `tello.rotate_counter_clockwise(x)` | Turn left | 1–360 |
| `tello.flip_forward()` | Flip (also `flip_back`, `flip_left`, `flip_right`) | battery ≥ 50 % |
| `tello.set_speed(x)` | Speed for the next moves | 10–100 cm/s |
| `tello.emergency()` | Motors off immediately – the drone falls! | emergency only |

## Drone information

Print values to the Thonny shell, e.g. on a key press: `print("Height:", tello.get_height(), "cm")`.

| Command | Returns |
| --- | --- |
| `tello.get_battery()` | Battery in % |
| `tello.get_height()` | Height in cm |
| `tello.get_temperature()` | Temperature in °C |
| `tello.get_flight_time()` | Flight time in s |

## Display and top LED

The 8×8 display and the LED on top work without flying – test them with the drone on the table. Add this helper once, above the loop (it is already in **Simple-Remote-Control_Display.py**):

```python
def show(cmd):
    answer = tello.send_command_with_return("EXT " + cmd)
    print("Display:", answer)
```

| Command | What it shows |
| --- | --- |
| `show("mled s r A")` | Letter A in red (`r` red, `b` blue, `p` purple) |
| `show("mled s p heart")` | A purple heart |
| `show("mled l b 1.5 MERHABA")` | Text scrolling left (`l` `r` `u` `d`), speed 0.1–2.5 |
| `show("mled g " + pattern)` | Your own picture: 64 characters `r` `b` `p` `0`, row by row |
| `show("mled g 0")` | Display off |
| `show("led 255 0 0")` | Top LED red (R G B, 0–255 each) |
| `show("led bl 2 255 0 0 0 0 255")` | Top LED blinks red/blue, 2 times per second |

Text: only A–Z, 0–9 and simple signs, max 70 characters, no spaces (use `-`). Letters like ä, ç, ş, ğ, ı do not work.

::: {style="page-break-inside:avoid"}
Example picture (arrow up):

```python
arrow = ("000rr000"
         "00rrrr00"
         "0rrrrrr0"
         "rrrrrrrr"
         "000rr000"
         "000rr000"
         "000rr000"
         "000rr000")
show("mled g " + arrow)
```
:::

## Rules and tips

- Fly only in the marked area, with nobody in front of the drone.
- Check the battery before take-off: below 20 %, change the battery.
- Click on the video window before you press a key – otherwise the drone does not react.
- Press one key, then wait: while the drone moves, the video stands still.
- `q` always lands. Keep it free for every program.
- Something goes wrong? Press `q` – and tell your teacher.
