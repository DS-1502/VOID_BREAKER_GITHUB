from game.utils import clamp, norm_uid
from game.config import SHIPS, SECTORS

def test_uid_normalization():
    assert norm_uid("aa bb cc dd") == "AA BB CC DD"
    assert norm_uid("  AA   BB CC DD ") == "AA BB CC DD"

def test_ship_roster_and_rfid_lock():
    assert list(SHIPS) == ["RAVEN", "VOLT", "ORION", "ECLIPSE"]
    assert SHIPS["ECLIPSE"]["rfid"] is True
    assert all(not SHIPS[n]["rfid"] for n in ("RAVEN", "VOLT", "ORION"))

def test_sector_progression_data():
    assert len(SECTORS) == 3
    assert SECTORS[0]["spawn"] > SECTORS[1]["spawn"] > SECTORS[2]["spawn"]

def test_clamp():
    assert clamp(4,0,3) == 3
    assert clamp(-1,0,3) == 0
    assert clamp(2,0,3) == 2


def test_ship_shields_are_hit_point_pools_with_distinct_balance():
    values = {name: spec["shield"] for name, spec in SHIPS.items()}
    assert all(value >= 2.5 for value in values.values())
    assert values["ORION"] > values["RAVEN"] > values["VOLT"]
    assert values["ECLIPSE"] > values["VOLT"]


def test_cinematic_sprite_assets_are_present_and_have_alpha():
    from pathlib import Path
    import struct

    root = Path(__file__).resolve().parents[1] / "assets"
    names = ("raven", "volt", "orion", "eclipse", "scout", "raider", "hunter", "boss")
    for name in names:
        path = root / "ships" / f"{name}.png"
        data = path.read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n"
        width, height = struct.unpack(">II", data[16:24])
        assert width >= 100 and height >= 100
        # PNG IHDR color type 6 is RGBA, preserving transparent sprite edges.
        assert data[25] == 6


def test_gameplay_background_is_full_hd_and_full_bleed():
    from pathlib import Path
    from PIL import Image, ImageStat

    path = Path(__file__).resolve().parents[1] / "assets" / "gameplay_outer_belt_filled.jpg"
    with Image.open(path) as image:
        assert image.size == (1600, 900)
        top = image.crop((0, 0, 1600, 80)).convert("RGB")
        bottom = image.crop((0, 820, 1600, 900)).convert("RGB")
        assert Image.Image.getbbox(top)
        assert Image.Image.getbbox(bottom)
        assert ImageStat.Stat(top).stddev[0] > 2
        assert ImageStat.Stat(bottom).stddev[0] > 2


def test_three_sector_environments_exist_and_are_visually_distinct():
    from pathlib import Path
    from PIL import Image, ImageChops

    root = Path(__file__).resolve().parents[1] / "assets"
    files = (
        root / "gameplay_outer_belt_filled.jpg",
        root / "gameplay_orbital_ruins.png",
        root / "gameplay_void_core.png",
    )
    images = []
    for path in files:
        assert path.is_file() and path.stat().st_size > 100_000
        with Image.open(path) as image:
            assert image.width >= 1500 and image.height >= 840
            images.append(image.convert("RGB").resize((96, 54)))
    assert ImageChops.difference(images[0], images[1]).getbbox()
    assert ImageChops.difference(images[1], images[2]).getbbox()


def test_hangar_environment_is_full_frame_and_not_a_ui_mockup():
    from pathlib import Path
    from PIL import Image, ImageStat

    path = Path(__file__).resolve().parents[1] / "assets" / "hangar_command_bay.png"
    assert path.is_file() and path.stat().st_size > 500_000
    with Image.open(path) as image:
        assert image.width >= 1600 and image.height >= 900
        rgb = image.convert("RGB")
        assert ImageStat.Stat(rgb).stddev[1] > 20


def test_menu_and_result_button_hitboxes_match_rendered_layout():
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / "game" / "engine.py").read_text()
    assert 'self.panel(rect,accent,fill,13,2 if hover else 1)' in source
    assert 'self.menu_buttons.append((rect,label))' in source
    assert 'for i,(r,label) in enumerate(self.menu_buttons)' in source
    assert 'self.button((350,690,390,76),"RETRY MISSION",RED)' in source
    assert 'pygame.Rect(350,690,390,76)' in source
    assert 'self.button((860,690,390,76),"RETURN TO HANGAR",CYAN)' in source
    assert 'pygame.Rect(860,690,390,76)' in source


def test_reference_led_scene_art_is_present_and_full_frame():
    from pathlib import Path
    from PIL import Image
    assets = Path(__file__).resolve().parents[1] / "assets"
    for name in ("loading_cinematic.png", "login_terminal.png", "mission_failed_bg.png"):
        path = assets / name
        assert path.is_file() and path.stat().st_size > 100_000
        with Image.open(path) as image:
            assert image.size == (1600, 900)


def test_sector_maps_crossfade_when_progression_changes_environment():
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / "game" / "engine.py").read_text()
    assert "self.transition_from=old_sector; self.transition_time=self.transition_duration" in source
    assert "old_layer.set_alpha(alpha)" in source
    assert "self.sector=min(2,(self.round_no-1)//2)" in source


def test_login_and_ship_actions_use_the_redesigned_rendered_coordinates():
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / "game" / "engine.py").read_text()
    assert 'self.button((230,625,400,76),"CONTINUE AS GUEST"' in source
    assert 'pygame.Rect(230,625,400,76)' in source
    assert 'self.button((955,635,430,66),"CONTINUE AS REGISTERED"' in source
    assert 'pygame.Rect(955,635,430,66)' in source
    assert 'self.button((1030,700,370,72),"CONFIRM STARFIGHTER' in source
    assert 'pygame.Rect(1030,700,370,72)' in source


def test_vivid_hangar_art_is_packaged_and_full_frame():
    from pathlib import Path
    from PIL import Image
    asset = Path(__file__).resolve().parents[1] / "assets" / "hangar_command_bay_vivid.png"
    assert asset.is_file() and asset.stat().st_size > 1_000_000
    with Image.open(asset) as image:
        assert image.width >= 1600 and image.height >= 900
        assert image.mode in ("RGB", "RGBA")
