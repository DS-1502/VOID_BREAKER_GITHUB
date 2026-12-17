from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1] / "game" / "engine.py"
SOURCE = ENGINE.read_text(encoding="utf-8")

def test_menu_uses_vivid_hangar_and_distinct_brand_lockup():
    assert 'hangar_command_bay_vivid.png' in SOURCE
    assert 'self.brand_font=pygame.font.SysFont("segoeui",88,bold=True,italic=True)' in SOURCE
    assert 'A SPACE SURVIVAL SHOOTER' in SOURCE
    assert 'HANGAR 07  /  FLIGHT OPERATIONS' in SOURCE

def test_menu_contains_five_flight_commands_and_exit_is_confirmed():
    assert 'EXIT TO DESKTOP' in SOURCE
    assert 'self.scene="exit_confirm"' in SOURCE
    assert 'def exit_confirm(self,dt):' in SOURCE
    assert 'STAY IN HANGAR' in SOURCE
    assert 'CLOSE VOID BREAKER?' in SOURCE

def test_pause_screen_has_clear_resume_and_hangar_actions():
    assert 'MISSION SYSTEMS ON STANDBY' in SOURCE
    assert 'RESUME MISSION' in SOURCE
    assert 'RETURN TO HANGAR' in SOURCE
    assert 'pygame.Rect(475,535,300,72)' in SOURCE
    assert 'pygame.Rect(825,535,300,72)' in SOURCE

def test_menu_buttons_and_click_targets_share_the_same_rectangles():
    assert 'self.menu_buttons.append((rect,label))' in SOURCE
    assert 'for i,(r,label) in enumerate(self.menu_buttons)' in SOURCE

def test_exit_confirmation_keyboard_and_mouse_paths_exist():
    assert 'elif self.scene=="exit_confirm":self.scene="menu"' in SOURCE
    assert 'pygame.Rect(470,555,300,76)' in SOURCE
    assert 'pygame.Rect(830,555,300,76)' in SOURCE

def test_gameplay_sector_assets_and_hardware_are_preserved():
    assert 'gameplay_orbital_ruins.png' in SOURCE
    assert 'gameplay_void_core.png' in SOURCE
    assert 'REGISTERED_UID' in SOURCE
    assert 'HardwareBridge' in SOURCE


def test_mission_failed_score_values_are_right_aligned_inside_statistics_panel():
    assert 'self.right_text(value,1440,yy-3,WHITE,self.stat_value_font,250)' in SOURCE
    assert 'self.panel((830,330,650,300)' in SOURCE
    assert 'self.fit_text("SHIP SIGNAL LOST"' in SOURCE


def test_ship_selection_access_badges_use_separate_safe_areas():
    assert 'self.panel((x+16,194,142,30)' in SOURCE
    assert 'self.panel((x+card_w-126,194,110,30)' in SOURCE
    assert 'self.fit_text(spec["role"].upper()' in SOURCE


def test_ability_balance_and_distinct_effects_are_implemented():
    assert 'self.next_unlock={"A":50,"3":250,"2":500}' in SOURCE
    assert 'self.ability[key]=min(self.ability[key]+1, 3 if key=="A" else 1)' in SOURCE
    assert 'self.emp_effect=.72' in SOURCE
    assert 'self.lance_effect=.82' in SOURCE
    assert 'abs(enemy["x"]-p["x"])<=82' in SOURCE
    assert 'EMP PULSE  ·  LOCAL HOSTILES DISRUPTED' in SOURCE
    assert 'VOID LANCE  ·  ALIGN YOUR SHIP WITH THE TARGET' in SOURCE


def test_score_hud_has_clearer_visual_hierarchy():
    assert 'self.text("MISSION SCORE"' in SOURCE
    assert 'self.text(f"{self.score:07d}"' in SOURCE


def test_creator_credit_is_prominent_and_not_plain_footer_copy():
    assert 'def creator_credit(self, center_x, y, accent=CYAN, width=520):' in SOURCE
    assert 'GAME CONCEPT BY DHVAN SHAH' in SOURCE


def test_mission_result_buttons_match_their_mouse_hitboxes():
    assert 'self.button((350,690,390,76),"RETRY MISSION",RED)' in SOURCE
    assert 'self.button((860,690,390,76),"RETURN TO HANGAR",CYAN)' in SOURCE
    assert 'pygame.Rect(350,690,390,76).collidepoint(pos)' in SOURCE
    assert 'pygame.Rect(860,690,390,76).collidepoint(pos)' in SOURCE


def test_lance_tick_has_player_reference_before_target_alignment_check():
    update = SOURCE.split('    def update_game(self,dt,keys):', 1)[1].split('    def draw_hud(self):', 1)[0]
    assert 'p=self.player' in update
    assert update.index('p=self.player') < update.index('abs(enemy["x"]-p["x"])<=82')


def test_keyboard_and_keypad_ability_aliases_remain_mapped():
    assert 'pygame.K_j:self.use_ability("A")' in SOURCE
    assert 'pygame.K_k:self.use_ability("3")' in SOURCE
    assert 'pygame.K_l:self.use_ability("2")' in SOURCE
    assert 'if key in self.ability:self.use_ability(key)' in SOURCE


def test_creator_credit_is_only_on_main_menu():
    assert 'GAME CONCEPT BY DHVAN SHAH' in SOURCE
    assert SOURCE.count('self.creator_credit(') == 1


def test_loading_screen_uses_its_own_vivid_asset_and_no_creator_credit():
    from pathlib import Path
    from PIL import Image, ImageStat
    asset = Path(__file__).resolve().parents[1] / "assets" / "loading_cinematic.png"
    with Image.open(asset) as image:
        assert image.size == (1600, 900)
        assert ImageStat.Stat(image.convert("RGB")).stddev[2] > 35
    loading = SOURCE.split("    def loading(self,dt):", 1)[1].split("    def menu_ambience", 1)[0]
    assert "self.background(dt,0)" in loading
    assert "GAME CONCEPT BY DHVAN SHAH" not in loading
    assert "INITIALISING FLIGHT SYSTEMS" in loading


def test_abilities_do_not_replenish_shield_and_keep_distinct_roles():
    ability = SOURCE.split("    def use_ability(self,key):", 1)[1].split("    def hit_player(self):", 1)[0]
    assert 'self.player["shield"]' not in ability
    assert 'p["shield"]' not in ability
    assert 'SPREAD VOLLEY  ·  SEVEN-ANGLE BURST' in ability
    assert 'EMP PULSE  ·  LOCAL HOSTILES DISRUPTED' in ability
    assert 'VOID LANCE  ·  ALIGN YOUR SHIP WITH THE TARGET' in ability
    assert 'self.next_unlock={"A":50,"3":250,"2":500}' in SOURCE


def test_shield_is_not_passively_regenerated_during_gameplay():
    update = SOURCE.split("    def update_game(self,dt,keys):", 1)[1].split("    def draw_hud(self):", 1)[0]
    assert 'p["shield"]+=' not in update
    assert 'self.player["shield"]+=' not in update
    # Explicit restoration remains reserved for the one-time RFID revive.
    assert 'self.player["shield"]=5.0' in SOURCE
