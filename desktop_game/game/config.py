from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
DATA = ROOT / "data"
WIDTH, HEIGHT = 1600, 900
FPS = 60
TITLE = "VOID BREAKER"
# Keep the registered card UID out of the public repository.
# Set it in desktop_game/game/private_config.py on your own machine.
try:
    from .private_config import REGISTERED_UID
except ImportError:
    REGISTERED_UID = os.getenv("VOID_BREAKER_REGISTERED_UID", "").strip()

SHIPS = {
    "RAVEN": {"role": "Precision interceptor", "speed": 430, "fire_delay": .19, "damage": 1.00, "shield": 3.00, "color": (65, 190, 255), "rfid": False},
    "VOLT": {"role": "Rapid assault craft", "speed": 455, "fire_delay": .16, "damage": .88, "shield": 2.50, "color": (255, 91, 82), "rfid": False},
    "ORION": {"role": "Defensive heavy craft", "speed": 370, "fire_delay": .22, "damage": 1.22, "shield": 4.20, "color": (177, 105, 255), "rfid": False},
    "ECLIPSE": {"role": "Registered pilot prototype", "speed": 450, "fire_delay": .15, "damage": 1.12, "shield": 3.50, "color": (255, 184, 66), "rfid": True},
}

SECTORS = [
    {"name": "OUTER BELT", "subtitle": "Debris fields · Patrol formations", "tint": (13, 34, 63), "spawn": 1.10, "speed": 1.00},
    {"name": "ORBITAL RUINS", "subtitle": "Derelict structures · Hunter squadrons", "tint": (39, 24, 70), "spawn": .82, "speed": 1.18},
    {"name": "THE VOID CORE", "subtitle": "Anomaly zone · Elite hostiles", "tint": (66, 18, 57), "spawn": .62, "speed": 1.36},
]
