"""'Is this key held down', on any OS, via pynput.

Keys are read system-wide, so they work even if the terminal loses focus.

    Windows   no setup
    macOS     the terminal app needs Input Monitoring permission
              (System Settings > Privacy & Security); without it keys do nothing
    Linux     needs an X11 session; under Wayland pynput cannot see global keys
"""
_held = set()
_listener = None


def _name(key):
    char = getattr(key, "char", None)
    if char:
        return char.lower()
    name = getattr(key, "name", None)
    return name.split("_")[0] if name else None  # shift_r -> shift


def _start():
    global _listener
    if _listener is not None:
        return
    try:
        from pynput import keyboard
    except Exception as e:  # pynput raises at import when there is no display to attach to
        raise RuntimeError(
            "Keyboard input is unavailable: pynput could not start "
            f"({type(e).__name__}: {e}). On Linux this needs an X11 session."
        ) from e
    _listener = keyboard.Listener(
        on_press=lambda k: _held.add(_name(k)),
        on_release=lambda k: _held.discard(_name(k)),
    )
    _listener.daemon = True
    _listener.start()


def down(*names):
    """True if any of the named keys is held: letters, digits, 'up', 'left', 'esc', 'shift'."""
    _start()
    return any(n in _held for n in names)
