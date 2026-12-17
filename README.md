<div align="center">
  <img src="media/banner.webp" alt="VOID BREAKER — Deep Space Combat / Survival Protocol" width="100%" />
  <h1>VOID BREAKER</h1>
  <h3>A CINEMATIC SPACE-SURVIVAL SHOOTER</h3>
  <p><em>Choose your starfighter. Survive hostile sectors. Push your flight record further into the void.</em></p>
  <p><strong>Created and developed by Dhvan Shah</strong></p>
</div>

---

## 01 / MISSION BRIEF

### A fight beyond the frontier

**VOID BREAKER** is an arcade-style space-survival shooter developed in Python using Pygame. Players enter a pilot terminal, choose an access mode and starfighter, then fight through hostile sectors that become progressively more difficult.

The desktop game supports keyboard controls and an optional **Arduino Uno R3 flight controller** with a physical joystick, 4×4 keypad and RC522 RFID reader. The Arduino controller adds physical movement, ability controls and registered-pilot identification; it is not required for standard keyboard play.

> **Repository note:** This repository is the project's source-code and development showcase. It does not include a prebuilt public Windows release. The screenshots and gameplay recording below show the game running on the developer's computer.

## 02 / FLIGHT OPERATIONS

The hangar menu is the starting point for a flight. It provides access to a new mission, a suspended flight where available, pilot records, system settings and the desktop exit option.

![VOID BREAKER main menu](media/screenshots/01-main-menu.webp)

*The main flight-operations menu, including New Game, Resume Flight, Pilot Records and System Settings.*

### Pilot access

- **Guest Flight:** Start without a registered RFID card. A callsign can be entered for the session.
- **Registered Pilot:** Scan the configured RFID card at the pilot-login prompt to load its associated pilot profile and progression.
- **Pilot Records:** Review locally stored flight records from within the game.

## 03 / SELECT YOUR STARFIGHTER

Four starfighter profiles are available. Each craft has a different balance of firepower, shield strength, mobility and firing rate.

![VOID BREAKER starfighter selection](media/screenshots/02-starfighter-selection.webp)

*The starfighter selection screen. ECLIPSE is reserved for registered pilots.*

| Starfighter | Flight role | Access |
|---|---|---|
| **RAVEN** | Precision interceptor | Standard pilot access |
| **VOLT** | Rapid assault craft | Standard pilot access |
| **ORION** | Defensive heavy craft | Standard pilot access |
| **ECLIPSE** | Registered pilot prototype | Registered RFID pilot |

## 04 / SURVIVAL SYSTEM

A mission is built around survival, score and increasingly hostile encounters.

- **Three lives:** A run begins with three lives.
- **Automatic fire:** The primary weapon fires automatically during combat.
- **Three abilities:** Spread Volley, EMP Pulse and Void Lance consume score-earned charges.
- **Three sectors:** Outer Belt, Orbital Ruins and The Void Core increase the pressure as the run progresses.
- **Permanent mission end:** Losing all available lives ends the run and records its final statistics.
- **Registered-pilot revive:** A registered pilot can scan the registered card during the short on-screen revive window for one additional life and a temporary shield. This can be used once per run.

![VOID BREAKER mission failed screen](media/screenshots/03-mission-failed.webp)

*The mission summary records the final score, sector reached, hostiles destroyed and survival time.*

## 05 / HOW TO RUN THE DESKTOP GAME

The project is developed for Windows desktop use. The Arduino controller is optional; keyboard mode works without it.

### Requirements

- Windows 10 or 11 (64-bit)
- Python 3 (64-bit) with the Python Launcher (`py`)
- The complete repository folder, extracted locally

### Step 1 — Get the project

Download the repository using **Code → Download ZIP**, then extract it. Keep the `desktop_game` folder and all of its subfolders together. Do not run the game from inside the ZIP preview.

### Step 2 — Install the game dependencies

Open the extracted repository in VS Code. Open **Terminal → New Terminal**, then run:

```powershell
cd desktop_game
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks virtual-environment activation, run the installer by double-clicking `desktop_game/setup_windows.bat`, or install without activation:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Step 3 — Launch VOID BREAKER

From inside the `desktop_game` folder, run:

```powershell
python main.py
```

Alternatively, double-click `launch_game.bat`.

**Important:** Run `main.py` from inside `desktop_game`, not from the repository root. The game loads its `game/` and `assets/` folders relative to this location.

## 06 / KEYBOARD CONTROLS

| Action | Keyboard |
|---|---|
| Move | W / A / S / D or Arrow keys |
| Primary weapon | Automatic fire |
| Spread Volley | J |
| EMP Pulse | K |
| Void Lance | L |
| Pause / resume | Space or Esc |
| Fullscreen | F11 |
| Windowed mode | F10 |
| Menu navigation | Up / Down, then Enter |
| Starfighter selection | Left / Right, then Enter |

Follow the prompts displayed on each game screen for login, confirmation and menu-specific actions.

## 07 / ARDUINO FLIGHT CONTROLLER

The Arduino edition connects an **Arduino Uno R3** to the desktop game over USB serial. The firmware sends joystick, keypad and RFID events to the Python game at **115200 baud**.

### Hardware required

- Arduino Uno R3
- Analog joystick module
- 4×4 matrix keypad
- RC522 RFID reader and compatible RFID card/tag
- Jumper wires and USB data cable

### Arduino IDE setup

1. Install and open the Arduino IDE.
2. Connect the Uno R3 using a USB data cable.
3. Select **Tools → Board → Arduino AVR Boards → Arduino Uno**.
4. Select the Uno's COM port under **Tools → Port**.
5. Open `desktop_game/arduino/void_breaker_controller/void_breaker_controller.ino`.
6. Install the following libraries through **Sketch → Include Library → Manage Libraries**:
   - `Keypad` by Mark Stanley and Alexander Brevig
   - `MFRC522`
7. Click **Verify**, then **Upload**.
8. After uploading, close Arduino IDE Serial Monitor. The game needs exclusive access to the serial port.

### Arduino Uno R3 pin mapping

| Module | Module pin | Arduino Uno R3 |
|---|---|---:|
| Joystick | VRx | A0 |
| Joystick | VRy | A1 |
| Joystick | SW | D6 |
| Joystick | VCC / GND | 5V / GND (check module rating) |
| Keypad | Rows 1–4 | D2, D3, D4, D5 |
| Keypad | Columns 1–4 | A2, A3, A4, A5 |
| RC522 | SDA / SS | D10 |
| RC522 | SCK | D13 |
| RC522 | MOSI | D11 |
| RC522 | MISO | D12 |
| RC522 | RST | D9 |
| RC522 | VCC | **3.3V only** |
| RC522 | GND | GND |

> **RC522 voltage warning:** The RC522 is a 3.3V module and its signal pins are not 5V tolerant. Use suitable 5V-to-3.3V logic-level shifting on Uno-to-RC522 signal lines (SS, SCK, MOSI and RST). Never connect RC522 VCC to 5V. Confirm the pin labels on your exact module before powering it.

### Configure your registered RFID card

The local development copy uses a private file at `desktop_game/game/private_config.py`. That file is intentionally ignored by Git and must not be committed publicly.

For a fresh clone or another computer:

1. Copy `desktop_game/game/private_config.example.py`.
2. Rename the copy to `private_config.py` in the same `game` folder.
3. Replace the placeholder with the UID of the card you want to register:

```python
REGISTERED_UID = "PASTE_YOUR_CARD_UID_HERE"
```

Keep the real UID in this local private file. Do not paste it into the public README, source examples, screenshots or issue reports.

### Start the game with Arduino connected

1. Upload the firmware and close Serial Monitor.
2. Connect the Uno to the PC over USB.
3. Open PowerShell inside `desktop_game`.
4. Run `python main.py`. The game attempts to identify a single likely Arduino serial device automatically.

If automatic detection does not choose the correct port, replace `COM5` below with the port shown in Arduino IDE → Tools → Port:

```powershell
$env:VOID_BREAKER_PORT = "COM5"
python main.py
```

### Arduino controls

| Action | Controller input |
|---|---|
| Move starfighter | Joystick |
| Pause / resume during gameplay | Joystick switch |
| Spread Volley | Keypad A |
| EMP Pulse | Keypad 3 |
| Void Lance | Keypad 2 |
| Pause / menu action | Keypad D (context-dependent) |
| Registered pilot login / revive | Scan the registered RFID card when prompted |

Keyboard controls remain available when the Arduino controller is disconnected.

## 08 / PROJECT STRUCTURE

```text
VOID_BREAKER/
├── README.md
├── .gitignore
├── media/
│   ├── banner.webp
│   ├── screenshots/
│   │   ├── 01-main-menu.webp
│   │   ├── 02-starfighter-selection.webp
│   │   └── 03-mission-failed.webp
│   └── video/
│       ├── gameplay-preview.webp
│       └── void-breaker-gameplay.mp4
└── desktop_game/
    ├── main.py
    ├── requirements.txt
    ├── setup_windows.bat
    ├── launch_game.bat
    ├── game/
    ├── assets/
    ├── arduino/
    ├── tests/
    └── data/
```

## 09 / TROUBLESHOOTING

| Issue | What to check |
|---|---|
| `py` is not recognised | Install 64-bit Python and enable the Python Launcher / PATH option. Reopen the terminal. |
| Dependencies fail to install | Confirm internet access and run the install command from `desktop_game`. |
| Game opens and closes | Run `python main.py` from the VS Code terminal inside `desktop_game` to see the error. |
| Arduino is not detected | Check the USB data cable and COM port. Set `VOID_BREAKER_PORT` manually if needed. |
| Serial permission / access denied | Close Arduino IDE Serial Monitor and all other programs using the COM port. |
| RFID card is not recognised | Check the firmware upload, RC522 wiring and local `private_config.py` UID. |
| RC522 does not respond | Check 3.3V power, common ground, SPI connections and logic-level shifting. |
| Keyboard works but Arduino does not | Test keyboard mode first, then troubleshoot the serial connection separately. |

## 10 / GAMEPLAY VIDEO

The recording below shows VOID BREAKER running on the developer's laptop, including the actual game flow and menus. Select the preview to open the MP4 recording.

<div align="center">
  <a href="media/video/void-breaker-gameplay.mp4">
    <img src="media/video/gameplay-preview.webp" alt="Watch the VOID BREAKER gameplay recording" width="85%" />
  </a>
  <p><strong>▶ WATCH THE VOID BREAKER GAMEPLAY VIDEO</strong></p>
  <p><a href="media/video/void-breaker-gameplay.mp4">Open or download the full gameplay recording (MP4)</a></p>
</div>

---

<div align="center">
  <strong>VOID BREAKER</strong><br />
  DEEP SPACE COMBAT // SURVIVAL PROTOCOL<br /><br />
  <strong>Created and developed by Dhvan Shah</strong>
</div>
