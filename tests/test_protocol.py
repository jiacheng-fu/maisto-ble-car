"""Packet and status-frame tests. No hardware needed."""
import pytest

from maisto_ble import LIGHT, Car, packet, parse_status


def test_packet_matches_frames_accepted_by_the_car():
    assert packet().hex() == "6680808080000099"
    assert packet(flags=LIGHT).hex() == "6680808080404099"
    with pytest.raises(ValueError):
        packet(steer=300)


def test_checksum_is_xor_of_the_five_payload_bytes():
    p = packet(steer=0x01, throttle=0xA8, flags=LIGHT)
    assert p[0] == 0x66 and p[7] == 0x99
    assert p[6] == p[1] ^ p[2] ^ p[3] ^ p[4] ^ p[5]


def test_status_frame():
    assert parse_status(bytes.fromhex("5a3c004000a50000")) == {"battery": 60, "lights": True}
    assert parse_status(b"\x00") is None


def test_car_driver_builds_the_expected_packets():
    car = Car(max_throttle=0x50)
    assert car._packet() == packet()
    car.set(steer=-1, throttle=0.5, lights=True)
    assert car._packet() == packet(steer=0x01, throttle=0xA8, flags=LIGHT)
    car.set(steer=5, throttle=-3)  # clamped
    assert car._packet() == packet(steer=0xFF, throttle=0x30, flags=LIGHT)


def test_key_names_do_not_depend_on_the_os_key_classes():
    from types import SimpleNamespace as Key

    from maisto_ble.keys import _name

    assert _name(Key(char="W")) == "w"
    assert _name(Key(name="shift_r")) == "shift"
    assert _name(Key(name="esc")) == "esc"
    assert _name(Key(char=None)) is None
