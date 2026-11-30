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

The 8×8 display and the LED on top work without flying – test them with the drone on the table. Start from **Simple-Remote-Control_Display.py**: it already contains this helper and a filter that keeps the drone’s answers in the right order.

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

::: {style="page-break-inside:avoid"}
## Sensors

The drone measures its surroundings – use the values in `if` decisions. The front sensor sits on the display module; this helper is also in **Simple-Remote-Control_Display.py** (key `3`):

```python
def front_distance():
    answer = tello.send_command_with_return("EXT tof?")   # e.g. "tof 481"
    return int(answer.split()[-1])                         # in mm
```
:::

| Command | Returns |
| --- | --- |
| `front_distance()` | Distance to the front in mm, up to about 1200; 8192 = nothing in range |
| `tello.get_distance_tof()` | Distance to the ground in cm |
| `tello.get_height()` | Height in cm |
| `tello.get_pitch()`, `tello.get_roll()`, `tello.get_yaw()` | Tilt forward, tilt sideways, turn – in degrees |

::: {style="page-break-inside:avoid"}
Example – “parking” in front of a wall:

```python
    elif key == ord("p"):        # p = fly to the wall, stop at 50 cm
        for i in range(10):      # max. 10 steps of 20 cm
            d = front_distance()
            print("Distance:", d, "mm")
            if d < 500:
                show("led 255 0 0")   # red = stop
                break                 # leave the for loop
            tello.move_forward(20)
```
:::

## Python in 60 seconds

Five building blocks are enough for this project. After a line ending in `:` the next lines move in by 4 spaces – that is how Python knows what belongs together.

| Building block | What it does | Example |
| --- | --- | --- |
| `print()` | Shows text and values in the Thonny shell | `print("Battery:", tello.get_battery(), "%")` |
| Variable | Stores a value under a name | `step = 50` then `tello.move_forward(step)` |
| `if` / `elif` / `else` | Does something only when a condition is true | see the traffic light below |
| `for` loop | Repeats lines a fixed number of times | `for i in range(4):` – 4 times |
| `time.sleep(x)` | Waits x seconds | `time.sleep(2)` |

::: {style="page-break-inside:avoid"}
Traffic light with the front sensor (`if` / `elif` / `else`):

```python
d = front_distance()
if d < 300:
    show("led 255 0 0")      # closer than 30 cm: red
elif d < 800:
    show("led 255 150 0")    # closer than 80 cm: yellow
else:
    show("led 0 255 0")      # free: green
```
:::

::: {style="page-break-inside:avoid"}
Square flight (`for` loop):

```python
for i in range(4):
    tello.move_forward(50)
    tello.rotate_clockwise(90)
```
:::

## Rules and tips

- Fly only in the marked area, with nobody in front of the drone.
- Check the battery before take-off: below 20 %, change the battery.
- Click on the video window before you press a key – otherwise the drone does not react.
- Press one key, then wait: while the drone moves, the video stands still.
- `q` always lands. Keep it free for every program.
- Something goes wrong? Press `q` – and tell your teacher.
