from game.hardware import HardwareBridge


class FakeSerial:
    def __init__(self, payload=b""):
        self.payload = bytearray(payload)
        self.is_open = True

    @property
    def in_waiting(self):
        return len(self.payload)

    def read(self, count):
        chunk = self.payload[:count]
        del self.payload[:count]
        return bytes(chunk)

    def close(self):
        self.is_open = False


def test_serial_parser_handles_split_records():
    bridge = HardwareBridge.__new__(HardwareBridge)
    bridge.ser = FakeSerial(b"JOY,0.25,-0.50,0\nKEY,A\nRFID,AA BB CC DD\n")
    bridge._rx_buffer = bytearray()
    bridge.joy = (0.0, 0.0, False)
    bridge.keys, bridge.cards = [], []
    bridge.status = "TEST"

    bridge.poll()
    assert bridge.joy == (0.25, -0.5, False)
    assert bridge.take_keys() == ["A"]
    assert bridge.take_cards() == ["AA BB CC DD"]


def test_serial_parser_keeps_incomplete_line_until_newline():
    bridge = HardwareBridge.__new__(HardwareBridge)
    bridge.ser = FakeSerial(b"KEY,")
    bridge._rx_buffer = bytearray()
    bridge.joy = (0.0, 0.0, False)
    bridge.keys, bridge.cards = [], []
    bridge.status = "TEST"

    bridge.poll()
    assert bridge.take_keys() == []
    bridge.ser.payload.extend(b"3\n")
    bridge.poll()
    assert bridge.take_keys() == ["3"]


def test_serial_parser_ignores_corrupt_joystick_sample_without_dropping_link():
    bridge = HardwareBridge.__new__(HardwareBridge)
    bridge.ser = FakeSerial(b"JOY,broken,0.2,0\nJOY,0.4,-0.3,1\n")
    bridge._rx_buffer = bytearray()
    bridge.joy = (0.0, 0.0, False)
    bridge.keys, bridge.cards = [], []
    bridge.status = "TEST"
    bridge.poll()
    assert bridge.joy == (0.4, -0.3, True)
    assert bridge.ser.is_open


def test_serial_parser_clamps_out_of_range_joystick_values():
    bridge = HardwareBridge.__new__(HardwareBridge)
    bridge.ser = FakeSerial(b"JOY,9,-9,0\n")
    bridge._rx_buffer = bytearray()
    bridge.joy = (0.0, 0.0, False)
    bridge.keys, bridge.cards = [], []
    bridge.status = "TEST"
    bridge.poll()
    assert bridge.joy == (1.0, -1.0, False)
