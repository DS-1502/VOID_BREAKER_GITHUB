"""Non-blocking Arduino serial bridge. Keyboard controls remain available offline."""
import os
import time


class HardwareBridge:
    def __init__(self, port=None):
        self.ser = None
        self._rx_buffer = bytearray()
        self.joy = (0.0, 0.0, False)
        self.keys, self.cards = [], []
        self.status = "KEYBOARD MODE · CONTROLLER NOT CONNECTED"
        self.port = (port or os.getenv("VOID_BREAKER_PORT", "")).strip()
        if self.port:
            self.connect(self.port)
        else:
            self.auto_connect()

    def auto_connect(self):
        """Connect only when one likely Arduino serial device is present."""
        try:
            from serial.tools import list_ports
            candidates = []
            for item in list_ports.comports():
                descriptor = f"{item.description or ''} {item.manufacturer or ''} {item.hwid or ''}".lower()
                if any(token in descriptor for token in ("arduino", "ch340", "usb serial", "usb-serial", "cp210", "ftdi")):
                    candidates.append(item.device)
            if len(candidates) == 1:
                self.connect(candidates[0])
            elif len(candidates) > 1:
                self.status = "MULTIPLE SERIAL DEVICES · SET VOID_BREAKER_PORT"
        except Exception:
            pass

    def connect(self, port):
        try:
            import serial
            self.ser = serial.Serial(port, 115200, timeout=0, write_timeout=0)
            self._rx_buffer.clear()
            time.sleep(1.8)  # Allow the Uno bootloader reset to finish.
            self.status = f"ARDUINO ONLINE · {port}"
            return True
        except Exception as exc:
            self.ser = None
            self._rx_buffer.clear()
            self.status = f"CONTROLLER OFFLINE · {exc}"
            return False

    def poll(self):
        if not self.ser:
            return
        try:
            waiting = self.ser.in_waiting
            if waiting:
                self._rx_buffer.extend(self.ser.read(waiting))
            # Parse complete lines only; USB serial can split one record across reads.
            while b"\n" in self._rx_buffer:
                raw, _, remainder = self._rx_buffer.partition(b"\n")
                self._rx_buffer = bytearray(remainder)
                line = raw.decode("ascii", "ignore").strip()
                if not line:
                    continue
                parts = line.split(",")
                if len(parts) == 4 and parts[0] == "JOY":
                    try:
                        x, y = float(parts[1]), float(parts[2])
                    except ValueError:
                        continue  # Ignore a corrupted joystick sample; keep the serial link alive.
                    self.joy = (max(-1.0, min(1.0, x)), max(-1.0, min(1.0, y)), parts[3] == "1")
                elif len(parts) == 2 and parts[0] == "KEY":
                    self.keys.append(parts[1].upper())
                elif len(parts) == 2 and parts[0] == "RFID":
                    self.cards.append(" ".join(parts[1].upper().split()))
        except Exception as exc:
            self.status = f"CONTROLLER DISCONNECTED · {exc}"
            self.close()

    def take_keys(self):
        items, self.keys = self.keys, []
        return items

    def take_cards(self):
        items, self.cards = self.cards, []
        return items

    def close(self):
        if self.ser:
            try:
                self.ser.close()
            except Exception:
                pass
        self.ser = None
        self._rx_buffer.clear()
