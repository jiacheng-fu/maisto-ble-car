# maisto-ble-car

[![tests](https://github.com/jiacheng-fu/maisto-ble-car/actions/workflows/tests.yml/badge.svg)](https://github.com/jiacheng-fu/maisto-ble-car/actions/workflows/tests.yml)

Drive a Maisto Tech Bluetooth RC car from a computer instead of the phone app.

The car ships with no physical remote: it is controlled from the Maisto TECH
phone app over Bluetooth Low Energy. This repo documents the protocol the app
uses and provides a small Python library and keyboard driver built on
[bleak](https://github.com/hbldh/bleak).

## Compatibility

**Driven and verified:**

| | |
|---|---|
| Brand | Maisto (Maisto Tech line) |
| Model | 1:41 Mini Metal 2024 Ford Mustang Dark Horse |
| Control | Bluetooth Low Energy, phone app only, no remote in the box |
| Vendor app | Maisto TECH (Android package `com.rxdrone.bletechcar`) |
| Advertised name | `Maisto Ford Mustang` |

**Expected to work, not yet driven:** the other cars the same app controls.
The app's car-driving screen has a single code path: it connects to service
`ae30` and sends the same 8-byte packet whatever the car is called, with no
per-model branching. The app also carries this list of Bluetooth names that
the car's control board can be set to, which points to one shared board
across the range:

- `Maisto Ford Mustang` (verified)
- `Maisto MB G-Class`, `Maisto MB G-Class Pol`, `Maisto MB G-Class Emer`
- `Maisto VW Van "Samba"`
- `Maisto Audi e-tron Sport`, `Maisto Audi Pol`
- `Maisto Bugatti Chiron`
- `Maisto FXX-K Evo`
- `Maisto Ferrari 296 GTB`
- `Macan`

That is evidence from reading the app, not from driving those cars. Steering
range, lights and top speed may differ per model. If you have one, run
`python probe.py --test lights` and please open an issue with the result.

**Will not work with:**

- Maisto cars that come with a 2.4 GHz handheld remote. Those do not use
  Bluetooth.
- RC cars from other brands, unless they happen to expose the same GATT
  service (`ae30`).

If you try another model, `python probe.py` lists the services it exposes;
see [docs/protocol.md](docs/protocol.md) for what to compare against.

## Platforms

The code has no operating-system-specific paths: Bluetooth goes through
bleak and key reading through pynput, both of which support all three.

| | Windows | macOS | Linux |
|---|---|---|---|
| Bluetooth backend (via bleak) | WinRT | CoreBluetooth | BlueZ |
| Permissions | none | Bluetooth for the terminal app; Input Monitoring for `wasd.py` | user must be allowed to use BlueZ (usually the default) |
| Keyboard driving | works anywhere | needs Input Monitoring, otherwise keys do nothing | needs an X11 session; not Wayland |
| Device address looks like | MAC address | CoreBluetooth UUID | MAC address |
| Hardware-free tests (CI) | run on every push | run when started by hand | run on every push |
| Driven the real car | yes | not yet | not yet |

You never need to type an address: every script finds the car by name. An
address copied from one machine will not work on another running macOS,
because macOS assigns its own identifiers.

## Status

| Part | State |
|---|---|
| Protocol: packet format, checksum, status frame | Verified on the car |
| Finding the car by name and connecting without pairing | Verified on the car |
| Headlights and drive tests in `probe.py` | Verified on the car |
| Keyboard driving (`wasd.py`) | Verified on the car with an earlier key reader; the current pynput version has not been driven yet |
| Pulsed "half" steering (Shift in `wasd.py`) | Implemented, effect on the car not measured |
| `Car` driver class | Unit-tested for packet contents, not yet run against the car |

All on-car verification so far was done from Windows 11; see the Platforms
table.

## Quick start

    git clone https://github.com/jiacheng-fu/maisto-ble-car
    cd maisto-ble-car
    python -m venv .venv

Activate the environment (`source .venv/bin/activate` on macOS and Linux,
`.venv\Scripts\activate` on Windows), then:

    pip install ".[keyboard,dev]"
    python -m pytest tests          # 5 tests, no hardware needed

Switch the car on and close the phone app (it would otherwise hold the
connection), then:

    python probe.py --test lights   # headlights blink three times; the car does not move
    python wasd.py                  # drive with WASD or the arrow keys

Keys in `wasd.py`: W/S or Up/Down for throttle, A/D or Left/Right to steer,
Shift for a gentler pulsed turn, 1/2/3 for speed, L for headlights, Q or Esc
to quit. Start on speed 1.

To use only the library from your own code, `pip install .` is enough; it
pulls in bleak and nothing else.

## Using it from code

```python
import asyncio
from maisto_ble import Car

async def main():
    async with Car() as car:            # scans for the car, connects, stops it on exit
        car.set(steer=0, throttle=0.5)  # steer: -1 left, 0 centre, +1 right
        await asyncio.sleep(1)
        car.set(steer=1, throttle=0.5, lights=True)
        await asyncio.sleep(1)

asyncio.run(main())
```

`Car` resends the latest command every 40 ms, as the app does. `throttle` runs
from -1.0 to 1.0 and is scaled by `max_throttle` (default `0x50`, a moderate
top speed).

For raw access, `maisto_ble.packet(steer, throttle, flags)` returns the eight
bytes to write to the control characteristic.

## Protocol in brief

Write to characteristic `0000ae03-0000-1000-8000-00805f9b34fb` in service
`0000ae30-…`, without response, every 40 ms:

    66  steer  80  throttle  80  flags  xor  99

- `80` is neutral for steering and throttle; throttle above `80` is forward.
- Flag `40` turns the headlights on.
- `xor` is the XOR of the five bytes before it.

The car reports battery percentage and light state on `0000ae05-…`. Full
details and how it was worked out are in [docs/protocol.md](docs/protocol.md).

## What the hardware does

- **Steering is three-position:** full left, centre, full right. Values in
  between are accepted but act the same as full lock.
- **Throttle is proportional.**
- **The car keeps acting on its last packet.** Always send neutral before
  disconnecting. `Car` and `wasd.py` do this on a normal exit; if a script is
  killed mid-drive, the car keeps going until it is switched off.

## Files

| Path | What it is |
|---|---|
| `maisto_ble/protocol.py` | Packet builder, status decoder, device discovery |
| `maisto_ble/car.py` | Async driver that resends the latest command at 25 Hz |
| `maisto_ble/keys.py` | Held-key reading on any OS (pynput) |
| `wasd.py` | Keyboard driving |
| `probe.py` | Connect, list GATT services, print status, lights/drive tests |
| `scan.py` | BLE scan with a baseline diff, for finding an unknown device |
| `docs/protocol.md` | Protocol write-up |

## Note

This project is not affiliated with or endorsed by Maisto or Ford. Product
names are used only to identify the hardware. The protocol notes describe what
the car accepts over the air so it can be driven from other software; no
vendor code is included.

MIT licensed.
