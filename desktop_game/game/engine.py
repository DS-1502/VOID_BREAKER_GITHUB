from __future__ import annotations
import math, random, sys
import pygame
from .config import WIDTH, HEIGHT, FPS, TITLE, ASSETS, SHIPS, SECTORS, REGISTERED_UID
from . import database
from .hardware import HardwareBridge
from .utils import clamp, norm_uid

WHITE=(236,244,255); MUTED=(151,174,199); CYAN=(66,205,255); GOLD=(255,190,82); RED=(255,75,91); DARK=(4,9,20)

class Starfield:
    def __init__(self, count=230):
        self.stars=[[random.randrange(WIDTH),random.randrange(HEIGHT),random.choice((1,1,1,2,2,3)),random.uniform(.35,1.5)] for _ in range(count)]
    def update(self, dt, speed):
        for s in self.stars:
            s[1]+=speed*s[3]*dt
            if s[1]>HEIGHT+3: s[0]=random.randrange(WIDTH); s[1]=-4
    def draw(self, surf):
        for x,y,r,_ in self.stars:
            c=min(255,150+r*32); pygame.draw.circle(surf,(c,c,min(255,c+25)),(int(x),int(y)),r)

class Game:
    def __init__(self):
        pygame.init(); pygame.display.set_caption(TITLE)
        self.window=pygame.display.set_mode((1280,720),pygame.RESIZABLE)
        self.canvas=pygame.Surface((WIDTH,HEIGHT)).convert()
        self.clock=pygame.time.Clock(); self.running=True; self.fullscreen=False
        # Use a widely available, highly legible Windows UI family. The previous
        # Bahnschrift fallback rendered thin/small on some systems and looked pixelated
        # after the 1600x900 canvas was reduced to the window size.
        self.font=pygame.font.SysFont("segoeui",25)
        self.small=pygame.font.SysFont("segoeui",22)
        self.body=pygame.font.SysFont("segoeui",29)
        self.heading=pygame.font.SysFont("segoeui",58,bold=True)
        self.title=pygame.font.SysFont("segoeui",76,bold=True)
        self.micro=pygame.font.SysFont("segoeui",19)
        self.menu_title=pygame.font.SysFont("segoeui",82,bold=True)
        self.menu_button=pygame.font.SysFont("segoeui",30,bold=True)
        self.menu_desc=pygame.font.SysFont("segoeui",21)
        self.brand_font=pygame.font.SysFont("segoeui",88,bold=True,italic=True)
        self.brand_sub=pygame.font.SysFont("segoeui",24,bold=True)
        self.menu_kicker=pygame.font.SysFont("consolas",18,bold=True)
        self.exit_title=pygame.font.SysFont("segoeui",60,bold=True)
        self.exit_body=pygame.font.SysFont("segoeui",27)
        self.creator_font=pygame.font.SysFont("segoeui",19,bold=True)
        self.stat_value_font=pygame.font.SysFont("segoeui",27,bold=True)
        self.score_font=pygame.font.SysFont("segoeui",49,bold=True)
        self.bg=self.load_image(ASSETS/"sector_outer_belt.png")
        if self.bg:
            self.bg=pygame.transform.smoothscale(self.bg,(WIDTH,HEIGHT))
        self.hangar_bg=self.load_image(ASSETS/"hangar_command_bay_vivid.png") or self.load_image(ASSETS/"hangar_command_bay.png")
        if self.hangar_bg:
            self.hangar_bg=pygame.transform.smoothscale(self.hangar_bg,(WIDTH,HEIGHT))
        self.loading_bg=self.load_image(ASSETS/"loading_cinematic.png")
        self.login_bg=self.load_image(ASSETS/"login_terminal.png")
        self.failed_bg=self.load_image(ASSETS/"mission_failed_bg.png")
        self.scene_plates={}
        for key, image in (("loading",self.loading_bg),("login",self.login_bg),("failed",self.failed_bg)):
            self.scene_plates[key]=pygame.transform.smoothscale(image,(WIDTH,HEIGHT)) if image else None
        self.game_bg=self.load_image(ASSETS/"gameplay_outer_belt_filled.jpg") or self.load_image(ASSETS/"gameplay_outer_belt.png")
        self.sector_bgs=[]
        for bg_path in (ASSETS/"gameplay_outer_belt_filled.jpg",ASSETS/"gameplay_orbital_ruins.png",ASSETS/"gameplay_void_core.png"):
            image=self.load_image(bg_path)
            if image is None:image=self.game_bg
            self.sector_bgs.append(pygame.transform.scale(image,(WIDTH,HEIGHT)) if image else None)
        if self.game_bg:
            self.game_bg=pygame.transform.scale(self.game_bg,(WIDTH,HEIGHT))
        self.ref=self.load_image(ASSETS/"approved_visual_reference.png")
        # High-detail transparent spacecraft artwork; vector silhouettes remain as a safe fallback.
        self.ship_sprites={}
        self.sprite_cache={}
        self.glow_cache={}
        self.panel_cache={}
        for sprite_name in ("raven","volt","orion","eclipse","scout","raider","hunter","boss"):
            try:
                self.ship_sprites[sprite_name]=pygame.image.load(str(ASSETS/"ships"/f"{sprite_name}.png")).convert_alpha()
            except (pygame.error, OSError):
                pass
        self.stars=Starfield(); self.hw=HardwareBridge(); database.init_db()
        # Static overlays are pre-rendered once instead of allocating large
        # alpha surfaces on every frame (important for steady 60 FPS rendering).
        self.vignette=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA)
        self.vignette.fill((0,4,13,75))
        self.sector_shades=[]
        for idx, sector_data in enumerate(SECTORS):
            shade=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA)
            pygame.draw.rect(shade,(*sector_data["tint"],62+idx*16),(0,0,WIDTH,HEIGHT))
            self.sector_shades.append(shade)
        self.scene="loading"; self.scene_time=0; self.toast=""; self.toast_time=0
        self.name=""; self.name_edit=""; self.uid=None; self.pending_uid=None; self.pilot=None
        self.ship_index=0; self.ship="RAVEN"; self.sector=0; self.round_no=1; self.round_left=90.; self.elapsed=0.
        self.score=0; self.kills=0; self.player=None; self.enemies=[]; self.player_shots=[]; self.enemy_shots=[]; self.particles=[]; self.asteroids=[]
        self.spawn_timer=0.; self.boss_spawned=False; self.round_break=0.; self.paused=False; self.revive_used=False; self.saved=False
        self.ability={"A":0,"3":0,"2":0}; self.next_unlock={"A":50,"3":250,"2":500}
        self.emp_effect=0.0; self.emp_radius=0.0; self.lance_effect=0.0; self.lance_tick=0.0
        self.fire_mult=1.; self.damage_mult=1.; self.last_joy_button=False; self.login_mode="guest"; self.settings_fullscreen=False
        self.menu_buttons=[]; self.menu_index=0; self.mouse_pos=(0,0); self.suspended=False; self.revive_pending=0.0; self.revive_prompt=False
        self.settings_tab="DISPLAY"; self.effects_enabled=True; self.show_fps=False
        self.transition_from=None; self.transition_time=0.0; self.transition_duration=2.4

    def load_image(self,path):
        try: return pygame.image.load(str(path)).convert()
        except Exception: return None

    def text(self, value, pos, color=WHITE, font=None, center=False, surface=None):
        target=surface or self.canvas; img=(font or self.font).render(str(value),True,color); rect=img.get_rect()
        if center: rect.center=pos
        else: rect.topleft=pos
        target.blit(img,rect); return rect

    def fit_text(self, value, pos, max_width, color=WHITE, font=None, center=False, min_size=14, bold=False):
        """Render a single-line label that always fits its allocated width."""
        chosen = font or self.font
        size = chosen.get_height()
        label = str(value)
        while chosen.size(label)[0] > max_width and size > min_size:
            size -= 1
            chosen = pygame.font.SysFont("segoeui", size, bold=bold)
        image = chosen.render(label, True, color)
        rect = image.get_rect()
        if center: rect.center = pos
        else: rect.topleft = pos
        self.canvas.blit(image, rect)
        return rect

    def right_text(self, value, right, y, color=WHITE, font=None, max_width=300):
        """Right-align values inside a panel rather than anchoring them by their left edge."""
        chosen = font or self.font
        label = str(value)
        size = chosen.get_height()
        while chosen.size(label)[0] > max_width and size > 14:
            size -= 1
            chosen = pygame.font.SysFont("segoeui", size, bold=True)
        image = chosen.render(label, True, color)
        rect = image.get_rect(topright=(right, y))
        self.canvas.blit(image, rect)
        return rect

    def creator_credit(self, center_x, y, accent=CYAN, width=520):
        """Give the game's creator a deliberate, readable credit rather than tiny footer text."""
        rect = pygame.Rect(center_x-width//2, y, width, 42)
        self.panel(rect, accent, (3, 12, 27, 220), 10, 1)
        self.text("GAME CONCEPT BY DHVAN SHAH", rect.center, WHITE, self.creator_font, True)

    def glow_line(self, a,b,color=CYAN,width=2):
        pygame.draw.line(self.canvas,(*color,),a,b,width)
        if width>1: pygame.draw.line(self.canvas,tuple(min(255,int(c*.35)) for c in color),a,b,width+5)

    def panel(self, rect, accent=CYAN, fill=(5,14,29,232), radius=18, border=2):
        key=(int(rect[2]),int(rect[3]),tuple(fill),int(radius))
        layer=self.panel_cache.get(key)
        if layer is None:
            layer=pygame.Surface((rect[2],rect[3]),pygame.SRCALPHA)
            pygame.draw.rect(layer,fill,layer.get_rect(),border_radius=radius)
            self.panel_cache[key]=layer
        self.canvas.blit(layer,rect[:2]); pygame.draw.rect(self.canvas,accent,rect,border,border_radius=radius)
        # restrained angular corner cuts
        x,y,w,h=rect; k=18
        for px,py,sx,sy in ((x,y,1,1),(x+w,y,-1,1),(x,y+h,1,-1),(x+w,y+h,-1,-1)):
            pygame.draw.line(self.canvas,accent,(px,py+sy*k),(px+sx*k,py),2)

    def button(self, rect, label, accent=CYAN, enabled=True, font=None):
        r=pygame.Rect(rect); hover=r.collidepoint(self.mouse_pos) and enabled
        fill=(14,37,58,245) if hover else (7,20,37,238)
        self.panel(rect,accent if enabled else (68,83,99),fill,12,2 if hover else 1)
        self.text(label,r.center,WHITE if enabled else MUTED,font or self.body,True)
        return r

    def background(self, dt, sector=None, motion=True):
        sec=self.sector if sector is None else sector
        self.canvas.fill(DARK)
        plate=None
        if self.scene in self.scene_plates and self.scene_plates[self.scene] is not None:
            plate=self.scene_plates[self.scene]
        elif self.scene in ("menu","exit_confirm","ship","records","controls","settings") and self.hangar_bg:
            plate=self.hangar_bg
        elif self.scene == "game" and self.sector_bgs:
            plate=self.sector_bgs[min(sec,2)]
        else:
            plate=self.bg
        if plate is None: plate=self.game_bg or self.bg
        if plate:
            self.canvas.blit(plate,(0,0))
        if self.scene == "game" and self.transition_time>0 and self.transition_from is not None:
            old=self.sector_bgs[min(self.transition_from,2)]
            if old is not None:
                alpha=int(255*clamp(self.transition_time/self.transition_duration,0,1))
                old_layer=old.copy(); old_layer.set_alpha(alpha); self.canvas.blit(old_layer,(0,0))
        if self.scene == "game":
            self.canvas.blit(self.sector_shades[min(sec,2)],(0,0))
        self.stars.update(dt,26+sec*20 if motion else 0); self.stars.draw(self.canvas)
        if self.scene in ("game", "login", "failed", "victory"):
            self.canvas.blit(self.vignette,(0,0))

    def toast_msg(self,msg): self.toast=msg; self.toast_time=2.5
    def draw_toast(self):
        if self.toast_time>0:
            w=min(760,max(360,self.small.size(self.toast)[0]+60)); r=(WIDTH//2-w//2,HEIGHT-78,w,44)
            self.panel(r,CYAN,(3,14,27,235),12,1); self.text(self.toast,(WIDTH//2,HEIGHT-56),WHITE,self.small,True)

    def ship_art(self, center, scale=1., color=CYAN, enemy=False, variant=0):
        x,y=center; s=scale
        # Use detailed hand-composed sprite artwork for the actual game entities.
        if self.ship_sprites:
            if enemy:
                sprite_key={0:"scout",1:"raider",2:"hunter",3:"boss"}.get(variant%4,"scout")
            else:
                sprite_key=("raven","volt","orion","eclipse")[variant%4]
            sprite=self.ship_sprites.get(sprite_key)
            if sprite is not None:
                target_h=max(34,int(150*s))
                factor=target_h/sprite.get_height()
                target=(max(24,int(sprite.get_width()*factor)),target_h)
                cache_key=(sprite_key,target)
                rendered=self.sprite_cache.get(cache_key)
                if rendered is None:
                    rendered=pygame.transform.scale(sprite,target)
                    self.sprite_cache[cache_key]=rendered
                rect=rendered.get_rect(center=(int(x),int(y)))
                # Cached engine glows avoid allocating and rasterising a surface per frame.
                if not enemy:
                    glow_key=(target,tuple(color))
                    glow=self.glow_cache.get(glow_key)
                    if glow is None:
                        glow=pygame.Surface((target[0]+34,target[1]+34),pygame.SRCALPHA)
                        pygame.draw.ellipse(glow,(*color,42),(5,target[1]//2,glow.get_width()-10,glow.get_height()//2+20))
                        self.glow_cache[glow_key]=glow
                    self.canvas.blit(glow,glow.get_rect(center=(int(x),int(y+target_h*.28))))
                self.canvas.blit(rendered,rect)
                return
        # Procedural vector craft fallback if an art asset is missing.
        hull=(154,184,211) if not enemy else (104,120,143)
        dark=(24,39,62) if not enemy else (42,26,42)
        pt=lambda dx,dy:(int(round(x+dx*s)),int(round(y+dy*s)))
        if variant % 4 == 0:  # RAVEN — balanced precision interceptor
            silhouette=[(0,-72),(-17,-22),(-72,34),(-63,49),(-15,33),(0,62),(15,33),(63,49),(72,34),(17,-22)]
            plating=[(0,-68),(-12,-14),(-57,34),(-12,23),(0,48),(12,23),(57,34),(12,-14)]
        elif variant % 4 == 1:  # VOLT — long swept assault wings
            silhouette=[(0,-76),(-13,-20),(-94,30),(-88,48),(-19,31),(0,58),(19,31),(88,48),(94,30),(13,-20)]
            plating=[(0,-70),(-10,-10),(-78,33),(-15,20),(0,44),(15,20),(78,33),(10,-10)]
        elif variant % 4 == 2:  # ORION — broad defensive heavy craft
            silhouette=[(0,-66),(-25,-15),(-86,18),(-88,55),(-26,43),(0,67),(26,43),(88,55),(86,18),(25,-15)]
            plating=[(0,-61),(-18,-9),(-73,24),(-20,31),(0,52),(20,31),(73,24),(18,-9)]
        else:  # ECLIPSE — sharp prototype with split wing tips
            silhouette=[(0,-82),(-14,-19),(-88,43),(-69,50),(-18,28),(0,62),(18,28),(69,50),(88,43),(14,-19)]
            plating=[(0,-75),(-9,-10),(-69,37),(-16,18),(0,48),(16,18),(69,37),(9,-10)]
        pygame.draw.polygon(self.canvas,dark,[pt(dx,dy) for dx,dy in silhouette])
        pygame.draw.polygon(self.canvas,hull,[pt(dx,dy) for dx,dy in plating])
        pygame.draw.polygon(self.canvas,color,[pt(0,-57),pt(-7,18),pt(0,36),pt(7,18)],0)
        pygame.draw.polygon(self.canvas,(205,234,255),[pt(0,-46),pt(-5,4),pt(0,15),pt(5,4)])
        for ex in (-34,34):
            pygame.draw.ellipse(self.canvas,(25,100,160),(int(x+ex*s-6*s),int(y+36*s),int(12*s),int(20*s)))
            pygame.draw.ellipse(self.canvas,(color),(int(x+ex*s-3*s),int(y+41*s),int(6*s),int(16*s)))
        if variant%2: pygame.draw.line(self.canvas,(255,255,255),pt(-42,22),pt(-13,10),max(1,int(2*s)))
        if not enemy:
            pygame.draw.circle(self.canvas,color,(int(x),int(y+63*s)),max(3,int(8*s)))

    def draw_header(self, title, subtitle=""):
        self.text(title,(WIDTH//2,62),WHITE,self.heading,True)
        if subtitle: self.text(subtitle,(WIDTH//2,112),MUTED,self.small,True)
        pygame.draw.line(self.canvas,(38,86,123),(180,145),(WIDTH-180,145),1)

    def loading(self,dt):
        # Dedicated high-energy transit artwork; intentionally distinct from the hangar menu.
        self.background(dt,0)
        # Keep the art vivid; use only a restrained lower information plate for legibility.
        self.panel((72,650,930,190),CYAN,(2,9,25,205),18,2)
        title_shadow=self.brand_font.render("VOID BREAKER",True,(0,0,0))
        title=self.brand_font.render("VOID BREAKER",True,(245,250,255))
        title_rect=title.get_rect(topleft=(112,665))
        self.canvas.blit(title_shadow,(title_rect.x+4,title_rect.y+5))
        self.canvas.blit(title,title_rect)
        self.text("A SPACE SURVIVAL SHOOTER",(118,778),CYAN,self.brand_sub)
        self.text("INITIALISING FLIGHT SYSTEMS  /  SYNCHRONISING NAVIGATION",(118,812),MUTED,self.micro)
        bar=(1040,742,440,20)
        pygame.draw.rect(self.canvas,(15,38,65),bar,border_radius=10)
        pygame.draw.rect(self.canvas,CYAN,bar,2,border_radius=10)
        progress=min(1.0,self.scene_time/3.6)
        if progress>0:
            pygame.draw.rect(self.canvas,(42,190,255),(bar[0]+3,bar[1]+3,int((bar[2]-6)*progress),bar[3]-6),border_radius=8)
        self.text("SYSTEM BOOT",(1040,700),WHITE,self.small)
        self.text(f"{int(progress*100):02d}%",(1480,785),WHITE,self.body,True)
        self.text("LOADING ASSETS     ·     CALIBRATING SYSTEMS     ·     ESTABLISHING LINK",(1040,824),MUTED,self.micro)
        if self.scene_time>3.6:
            self.scene="menu"; self.scene_time=0

    def menu_ambience(self,dt):
        """Lightweight hangar animation: drifting embers, runway pulses and flyby streaks."""
        t=self.scene_time
        # Moving traffic trails in the viewport add life without obscuring the hero craft.
        for i in range(3):
            phase=(t*0.22+i*0.37)%1.0
            x=int(780+phase*780)
            y=int(190+i*78+math.sin(t*0.8+i)*22)
            length=42+i*12
            pygame.draw.line(self.canvas,(22,105,170),(x-length,y),(x,y),2)
            pygame.draw.circle(self.canvas,(100,220,255),(x,y),2+i%2)
        # Subtle pulsing cyan and amber hangar indicators.
        pulse=int(90+55*(0.5+0.5*math.sin(t*2.4)))
        for x,y in ((42,560),(1540,585),(420,675),(1180,42)):
            pygame.draw.circle(self.canvas,(20, min(255,pulse+70),255),(x,y),3)
            pygame.draw.circle(self.canvas,(20,160,230),(x,y),9,1)
        # Small status sweep across the lower-right telemetry plate.
        sweep=int(1050+(t*115)%430)
        pygame.draw.line(self.canvas,(45,175,235),(sweep,745),(sweep,815),1)

    def menu(self,dt):
        self.background(dt,0)
        self.menu_ambience(dt)
        # Left side of the hangar art is intentionally darker and provides a clean brand/menu safe area.
        veil=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA)
        veil.fill((1,8,20,42))
        self.canvas.blit(veil,(0,0))

        # Brand lockup: no clipping, compact subtitle, and a restrained cyan/red accent.
        brand_shadow=self.brand_font.render("VOID BREAKER",True,(0,0,0))
        brand= self.brand_font.render("VOID BREAKER",True,(238,247,255))
        brand_rect=brand.get_rect(topleft=(82,58))
        self.canvas.blit(brand_shadow,(brand_rect.x+4,brand_rect.y+6))
        self.canvas.blit(brand,brand_rect)
        pygame.draw.line(self.canvas,RED,(88,165),(315,165),4)
        pygame.draw.line(self.canvas,CYAN,(315,165),(610,165),3)
        self.text("A SPACE SURVIVAL SHOOTER",(92,184),CYAN,self.brand_sub)
        self.text("HANGAR 07  /  FLIGHT OPERATIONS",(94,222),(188,213,230),self.menu_kicker)

        # A compact command deck leaves the fighter, planet and station visible.
        self.panel((72,270,565,548),CYAN,(2,12,28,218),20,2)
        self.text("FLIGHT COMMAND",(112,300),WHITE,self.small)
        self.text("SELECT YOUR NEXT OPERATION",(112,333),MUTED,self.menu_kicker)
        entries=(
            ("NEW GAME","Launch a new survival mission","01"),
            ("RESUME FLIGHT","Continue your suspended mission","02"),
            ("PILOT RECORDS","Rankings and flight history","03"),
            ("SYSTEM SETTINGS","Display and controller setup","04"),
            ("EXIT TO DESKTOP","Close VOID BREAKER","05"),
        )
        self.menu_buttons=[]
        x,y,w,h=104,374,500,72
        for i,(label,desc,num) in enumerate(entries):
            yy=y+i*82
            accent=RED if i==0 else GOLD if i==4 else CYAN
            rect=pygame.Rect(x,yy,w,h)
            hover=rect.collidepoint(self.mouse_pos) or i==self.menu_index
            fill=(13,47,72,242) if hover else (4,21,42,226)
            self.panel(rect,accent,fill,13,2 if hover else 1)
            self.text(num,(x+22,yy+14),accent,self.menu_kicker)
            label_font=self.menu_button
            self.text(label,(x+76,yy+10),WHITE,label_font)
            self.text(desc,(x+77,yy+43),(187,207,226),self.menu_desc)
            if hover:
                pygame.draw.line(self.canvas,accent,(x+7,yy+12),(x+7,yy+h-12),3)
            self.menu_buttons.append((rect,label))

        # Pilot / hangar telemetry sits in the lower-right, away from the ship silhouette.
        self.panel((690,824,500,52),GOLD if self.uid else CYAN,(2,12,26,205),11,1)
        self.text("PILOT CLEARANCE",(712,839),MUTED,self.menu_kicker)
        self.text("REGISTERED PILOT" if self.uid else "GUEST FLIGHT ACCESS",(930,837),GOLD if self.uid else CYAN,self.small)
        self.text("HANGAR SYSTEMS  ONLINE",(1220,846),(196,218,235),self.menu_kicker)
        self.creator_credit(300,842,CYAN,470)

    def exit_confirm(self,dt):
        self.background(dt,0)
        # Dim only enough to focus attention while retaining the animated hangar behind it.
        veil=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA)
        veil.fill((1,5,16,150))
        self.canvas.blit(veil,(0,0))
        # Red alert frame with a visible warning crest and two unambiguous choices.
        self.panel((365,245,870,420),RED,(5,10,24,246),22,3)
        cx=WIDTH//2
        pygame.draw.polygon(self.canvas,RED,[(cx,285),(cx-31,340),(cx+31,340)],3)
        pygame.draw.line(self.canvas,RED,(cx,301),(cx,321),4)
        pygame.draw.circle(self.canvas,RED,(cx,331),2)
        self.text("CLOSE VOID BREAKER?",(cx,390),WHITE,self.exit_title,True)
        self.text("Your flight deck session is about to end.",(cx,455),(206,220,237),self.exit_body,True)
        self.text("Any unsaved run progress may be lost.",(cx,493),MUTED,self.small,True)
        self.button((470,555,300,76),"EXIT TO DESKTOP",RED,True,self.menu_button)
        self.button((830,555,300,76),"STAY IN HANGAR",CYAN,True,self.menu_button)
        self.text("ENTER  /  CONFIRM EXIT       ESC  /  RETURN TO HANGAR",(cx,625),MUTED,self.menu_kicker,True)

    def login(self,dt):
        self.background(dt,0)
        veil=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA); veil.fill((1,8,19,118)); self.canvas.blit(veil,(0,0))
        self.text("PLAYER LOGIN",(WIDTH//2,92),WHITE,self.heading,True)
        self.text("CHOOSE HOW YOU WANT TO ENTER THE FLIGHT DECK",(WIDTH//2,145),MUTED,self.small,True)
        left=(92,205,675,545); right=(833,205,675,545)
        self.panel(left,CYAN,(3,15,31,238),18,2); self.panel(right,GOLD,(22,15,24,240),18,2)
        # Guest terminal
        self.text("01  /  OPEN ACCESS",(132,238),CYAN,self.micro)
        self.text("GUEST FLIGHT",(430,302),WHITE,self.heading,True)
        pygame.draw.circle(self.canvas,CYAN,(430,380),42,3)
        pygame.draw.circle(self.canvas,CYAN,(430,365),13,3)
        pygame.draw.arc(self.canvas,CYAN,(405,375,50,38),3.14,6.28,3)
        self.text("NO CARD REQUIRED  ·  START A NEW RUN",(430,445),MUTED,self.micro,True)
        self.text("CALLSIGN / DISPLAY NAME",(150,500),WHITE,self.micro)
        pygame.draw.rect(self.canvas,(2,8,18),(150,532,560,64),border_radius=8); pygame.draw.rect(self.canvas,CYAN,(150,532,560,64),2,border_radius=8)
        self.text((self.name_edit or "ENTER YOUR CALLSIGN")+"  ▏",(172,551),WHITE,self.body)
        self.button((230,625,400,76),"CONTINUE AS GUEST",CYAN,bool(self.name_edit.strip()) and not self.pending_uid)
        # Registered terminal
        self.text("02  /  REGISTERED ACCESS",(873,238),GOLD,self.micro)
        self.text("REGISTERED PILOT",(1170,302),WHITE,self.heading,True)
        # RFID reader glyph
        pygame.draw.rect(self.canvas,(8,13,22),(1085,340,170,112),border_radius=14); pygame.draw.rect(self.canvas,GOLD,(1085,340,170,112),2,border_radius=14)
        pygame.draw.circle(self.canvas,GOLD,(1170,395),10,2)
        for radius in (27,43): pygame.draw.arc(self.canvas,GOLD,(1170-radius,395-radius,2*radius,2*radius),-1.0,1.0,3)
        if self.pending_uid:
            self.text("CARD VERIFIED  /  UID ACCEPTED",(1170,480),GOLD,self.micro,True)
            self.text("EDIT PILOT CALLSIGN",(900,520),WHITE,self.micro)
            pygame.draw.rect(self.canvas,(2,8,18),(900,550,540,58),border_radius=8); pygame.draw.rect(self.canvas,GOLD,(900,550,540,58),2,border_radius=8)
            self.text((self.name_edit or (self.pilot or {}).get("name","VOID RIDER"))+"  ▏",(920,566),WHITE,self.body)
            self.button((955,635,430,66),"CONTINUE AS REGISTERED",GOLD)
        else:
            self.text("SCAN YOUR REGISTERED CARD",(1170,492),GOLD,self.body,True)
            self.text("HOLD YOUR CARD NEAR THE RFID READER",(1170,535),MUTED,self.micro,True)
            self.panel((965,585,410,92),GOLD,(34,23,8,205),10,1)
            self.text("UNLOCK ECLIPSE  ·  ONE REVIVE PER RUN",(1170,620),GOLD,self.small,True)
            self.text("WAITING FOR CARD SCAN",(1170,650),MUTED,self.micro,True)
        self.text("TYPE YOUR CALLSIGN  ·  ENTER TO CONTINUE  ·  ESC TO RETURN",(WIDTH//2,820),MUTED,self.micro,True)

    def ship_select(self,dt):
        self.background(dt,0)
        self.text("SELECT YOUR STARFIGHTER",(WIDTH//2,70),WHITE,self.heading,True)
        self.text("FOUR HULLS  /  FOUR FLIGHT PROFILES  /  ONE CHOICE",(WIDTH//2,122),MUTED,self.small,True)
        names=list(SHIPS); card_w=340; gap=28; x0=(WIDTH-(4*card_w+3*gap))//2
        self.ship_card_rects=[]
        for i,name in enumerate(names):
            spec=SHIPS[name]; x=x0+i*(card_w+gap); rect=(x,178,card_w,455)
            selected=i==self.ship_index; locked=bool(spec["rfid"] and not self.uid); accent=GOLD if spec["rfid"] else CYAN
            self.panel(rect,accent if selected else (65,91,117),(5,15,30,238),14,3 if selected else 1)
            if selected:
                self.panel((x+16,194,142,30),accent,(4,17,31,235),7,1)
                self.text("SELECTED HULL",(x+87,209),WHITE,self.micro,True)
            if spec["rfid"]:
                self.panel((x+card_w-126,194,110,30),GOLD,(30,19,5,238),7,1)
                self.text("RFID ONLY",(x+card_w-71,209),GOLD,self.micro,True)
            self.ship_art((x+card_w//2,330),.98,spec["color"],False,i)
            self.text(name,(x+card_w//2,432),WHITE,self.heading,True)
            self.fit_text(spec["role"].upper(),(x+card_w//2,477),card_w-34,MUTED,self.small,True,min_size=15)
            stats=(("FIREPOWER",spec["damage"]/1.3),("SHIELD",spec["shield"]/5.2),("MOBILITY",spec["speed"]/500),("FIRE RATE",.25/spec["fire_delay"]))
            for j,(label,value) in enumerate(stats):
                yy=520+j*23
                self.text(label,(x+18,yy),MUTED,self.micro)
                bar_x=x+135; bar_w=card_w-155
                pygame.draw.rect(self.canvas,(26,42,60),(bar_x,yy+4,bar_w,10),border_radius=5)
                pygame.draw.rect(self.canvas,accent,(bar_x,yy+4,int(bar_w*clamp(value,0,1)),10),border_radius=5)
            if locked:self.text("REGISTERED PILOT ACCESS",(x+card_w//2,615),GOLD,self.micro,True)
            self.ship_card_rects.append(pygame.Rect(rect))
        spec=SHIPS[names[self.ship_index]]; accent=GOLD if spec["rfid"] else CYAN
        self.panel((145,660,1310,150),accent,(3,12,26,238),14,2)
        self.ship_art((235,735),.48,spec["color"],False,self.ship_index)
        self.text(names[self.ship_index],(330,682),accent,self.body)
        self.fit_text("FLIGHT ROLE  /  "+spec["role"].upper(),(330,724),650,WHITE,self.small,min_size=16)
        access=("REGISTERED PILOT PROTOTYPE  ·  RFID CLEARANCE REQUIRED" if spec["rfid"] else "STANDARD FLIGHT CLEARANCE  ·  AVAILABLE TO ALL PILOTS")
        self.fit_text(access,(330,764),650,GOLD if spec["rfid"] else MUTED,self.micro,min_size=15)
        self.button((1030,700,370,72),"CONFIRM STARFIGHTER",accent,not spec["rfid"] or bool(self.uid))
        self.text("CLICK A HULL OR USE LEFT / RIGHT  ·  ENTER TO DEPLOY",(WIDTH//2,850),MUTED,self.micro,True)

    def start_run(self):
        spec=SHIPS[self.ship]; pilot=database.get_pilot(self.uid) if self.uid else None
        self.pilot=pilot
        self.fire_mult=1+min(3,(pilot or {}).get("fire_up",0))*.035
        self.damage_mult=spec["damage"]*(1+min(3,(pilot or {}).get("damage_up",0))*.04)
        shield_bonus=min(3,(pilot or {}).get("shield_up",0))*.3
        self.player={"x":WIDTH/2,"y":HEIGHT-145,"lives":3,"invuln":2.2,"shield":spec["shield"]+shield_bonus,"speed":spec["speed"],"cool":0}
        self.score=self.kills=0; self.elapsed=0.; self.round_no=1; self.sector=0; self.round_left=90.; self.round_break=0
        self.enemies=[]; self.player_shots=[]; self.enemy_shots=[]; self.particles=[]; self.spawn_timer=.5; self.boss_spawned=False
        self.ability={"A":0,"3":0,"2":0}; self.next_unlock={"A":50,"3":250,"2":500}
        self.emp_effect=0.0; self.emp_radius=0.0; self.lance_effect=0.0; self.lance_tick=0.0
        self.revive_used=False; self.revive_pending=0.0; self.revive_prompt=False; self.saved=False; self.paused=False; self.suspended=False; self.scene="game"

    def spawn_enemy(self):
        sector=min(self.sector,2); roll=random.random()
        kind="SCOUT" if roll<.48 else "RAIDER" if roll<.79 else "BRUTE" if roll<.94 else "HUNTER"
        if sector>=2 and roll>.77: kind="ELITE"
        stats={"SCOUT":(1,16,105,10),("RAIDER"):(2,23,78,20),("BRUTE"):(5,31,48,45),("HUNTER"):(2,19,125,30),("ELITE"):(7,34,65,70)}[kind]
        hp,r,speed,points=stats
        self.enemies.append({"x":random.randint(80,WIDTH-80),"y":-60,"kind":kind,"hp":hp,"maxhp":hp,"r":r,"speed":speed*(1+sector*.18)*(1+(self.round_no-1)*.06),"age":0.,"phase":random.random()*6.28,"fire":random.uniform(1.4,2.5),"points":points})

    def burst(self,x,y,color,count=12):
        for _ in range(count):
            a=random.random()*math.tau; speed=random.uniform(55,260)
            self.particles.append({"x":x,"y":y,"vx":math.cos(a)*speed,"vy":math.sin(a)*speed,"life":random.uniform(.25,.75),"max":.75,"color":color,"r":random.randint(2,5)})

    def kill_enemy(self,e):
        if e not in self.enemies:return
        self.enemies.remove(e); self.score+=e["points"]; self.kills+=1; self.burst(e["x"],e["y"],RED if e["kind"] in ("ELITE","BRUTE") else GOLD,18)
        for key,step in (("A",50),("3",250),("2",500)):
            while self.score>=self.next_unlock[key]:
                self.ability[key]=min(self.ability[key]+1, 3 if key=="A" else 1)
                self.next_unlock[key]+=step
                self.toast_msg(f"ABILITY CHARGED  ·  {key}")
        if self.uid:
            database.grant_score_upgrades(self.uid, self.score)

    def use_ability(self,key):
        # Tactical abilities never restore shield. Shield is depleted only by hits;
        # the sole in-run restoration is the explicitly requested one-time RFID revive.
        if not self.player or self.ability.get(key,0)<=0:return
        self.ability[key]-=1; p=self.player
        if key=="A":
            # Frequent tactical spread: seven narrow shots, useful for groups but not screen-clearing.
            for dx in (-.55,-.36,-.18,0,.18,.36,.55):
                self.player_shots.append({"x":p["x"],"y":p["y"]-55,"vx":dx*650,"vy":-850,"damage":self.damage_mult*1.2,"r":5})
            self.toast_msg("SPREAD VOLLEY  ·  SEVEN-ANGLE BURST")
        elif key=="3":
            # Scarce EMP: expanding pulse with moderate area damage and local projectile disruption.
            self.emp_effect=.72; self.emp_radius=0.0
            for e in self.enemies[:]:
                if math.hypot(e["x"]-p["x"],e["y"]-p["y"])<=390:
                    e["hp"]-=max(1.0,e["maxhp"]*.48)
                    if e["hp"]<=0:self.kill_enemy(e)
            for shot in self.enemy_shots[:]:
                if math.hypot(shot["x"]-p["x"],shot["y"]-p["y"])<=390:self.enemy_shots.remove(shot)
            self.burst(p["x"],p["y"],GOLD,24)
            self.toast_msg("EMP PULSE  ·  LOCAL HOSTILES DISRUPTED")
        elif key=="2":
            # Very rare aimed lance: narrow forward beam, damages targets only in its lane.
            self.lance_effect=.82; self.lance_tick=0.0
            self.toast_msg("VOID LANCE  ·  ALIGN YOUR SHIP WITH THE TARGET")

    def hit_player(self):
        p=self.player
        if p["invuln"]>0:return
        if p["shield"]>0:
            p["shield"]=max(0,p["shield"]-1.4); self.burst(p["x"],p["y"],CYAN,7); return
        p["lives"]-=1; p["invuln"]=1.8; self.burst(p["x"],p["y"],RED,24)
        if p["lives"]<=0:
            if self.uid and not self.revive_used:
                # Registered pilot gets a short window to physically scan the card.
                self.revive_pending=8.0
                self.revive_prompt=True
                self.toast_msg("SCAN REGISTERED RFID CARD TO REVIVE")
            else:
                self.finish_run(False)

    def finish_run(self,victory):
        if not self.saved:
            database.save_run(self.uid,self.name,self.score,self.kills,self.round_no,int(self.elapsed)); self.saved=True
        self.victory=victory; self.scene="victory" if victory else "failed"; self.scene_time=0

    def update_game(self,dt,keys):
        if self.paused:return
        if self.revive_pending>0:
            self.revive_pending=max(0.0,self.revive_pending-dt)
            if self.revive_pending<=0:
                self.revive_prompt=False
                self.finish_run(False)
            return
        self.elapsed+=dt
        p=self.player
        if self.emp_effect>0:
            self.emp_effect=max(0.0,self.emp_effect-dt)
            self.emp_radius=min(430.0,self.emp_radius+720*dt)
        if self.lance_effect>0:
            self.lance_effect=max(0.0,self.lance_effect-dt)
            self.lance_tick-=dt
            if self.lance_tick<=0:
                self.lance_tick=.18
                for enemy in self.enemies[:]:
                    if abs(enemy["x"]-p["x"])<=82 and enemy["y"]<p["y"]-35:
                        enemy["hp"]-=max(2.0,enemy["maxhp"]*.34)
                        if enemy["hp"]<=0:self.kill_enemy(enemy)
        if self.transition_time>0:
            self.transition_time=max(0.0,self.transition_time-dt)
            if self.transition_time<=0:self.transition_from=None
        if self.round_break>0:
            self.round_break-=dt
            if self.round_break<=0:
                if self.round_no>=6:
                    self.finish_run(True)
                    return
                self.round_no+=1; self.round_left=90.; old_sector=self.sector; self.sector=min(2,(self.round_no-1)//2); self.boss_spawned=False
                if self.sector!=old_sector:
                    self.transition_from=old_sector; self.transition_time=self.transition_duration
                self.toast_msg(f"SECTOR {self.sector+1}  ·  {SECTORS[self.sector]['name']}")
            return
        self.round_left-=dt
        if self.round_left<=0:
            self.round_left=0; self.round_break=3.0; self.enemies.clear(); self.enemy_shots.clear(); self.player_shots.clear()
            return
        p=self.player; dx=dy=0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:dx-=1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:dx+=1
        if keys[pygame.K_UP] or keys[pygame.K_w]:dy-=1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:dy+=1
        jx,jy,_=self.hw.joy
        # Keyboard and joystick are additive: either input works alone, and
        # simultaneous input never silently cancels the other controller.
        if abs(jx)>.10:dx+=jx
        if abs(jy)>.10:dy+=jy
        mag=math.hypot(dx,dy)
        if mag>1:dx/=mag;dy/=mag
        p["x"]=clamp(p["x"]+dx*p["speed"]*dt,45,WIDTH-45); p["y"]=clamp(p["y"]+dy*p["speed"]*dt,115,HEIGHT-65)
        p["invuln"]=max(0,p["invuln"]-dt); p["cool"]=max(0,p["cool"]-dt)
        if p["cool"]<=0:
            self.player_shots.append({"x":p["x"],"y":p["y"]-52,"vx":0,"vy":-930,"damage":self.damage_mult,"r":5})
            p["cool"]=SHIPS[self.ship]["fire_delay"]/self.fire_mult
        self.spawn_timer-=dt
        sector=min(self.sector,2); settings=SECTORS[sector]
        spawn_interval=max(.32,settings["spawn"]-min(.25,(self.round_no-1)*.025))
        cap=min(24,9+self.round_no*3)
        if self.spawn_timer<=0 and len(self.enemies)<cap:
            self.spawn_enemy(); self.spawn_timer=spawn_interval
        # sector 3 elite guardian enters once each later round
        if sector==2 and not self.boss_spawned and self.round_left<75:
            self.enemies.append({"x":WIDTH/2,"y":-100,"kind":"ELITE","hp":65+12*self.round_no,"maxhp":65+12*self.round_no,"r":55,"speed":38,"age":0.,"phase":0.,"fire":1.1,"points":500})
            self.boss_spawned=True
        for e in self.enemies[:]:
            e["age"]+=dt
            if e["kind"] in ("HUNTER","ELITE"):
                e["x"]+=math.sin(e["age"]*1.7+e["phase"])*e["speed"]*.65*dt
            else:e["x"]+=math.sin(e["age"]*1.25+e["phase"])*e["speed"]*.35*dt
            e["y"]+=e["speed"]*dt; e["x"]=clamp(e["x"],e["r"],WIDTH-e["r"])
            e["fire"]-=dt
            if e["fire"]<=0 and e["y"]>0:
                vx=(p["x"]-e["x"])*.17; self.enemy_shots.append({"x":e["x"],"y":e["y"]+e["r"],"vx":vx,"vy":250+sector*65+self.round_no*7})
                e["fire"]=max(.62,2.3-sector*.4-self.round_no*.04)
            if e["y"]>HEIGHT+80:self.enemies.remove(e)
            elif math.hypot(e["x"]-p["x"],e["y"]-p["y"])<e["r"]+25:
                if e in self.enemies:self.enemies.remove(e)
                self.hit_player()
        for b in self.player_shots[:]:
            b["x"]+=b["vx"]*dt; b["y"]+=b["vy"]*dt
            if b["y"]<-25 or b["x"]<-30 or b["x"]>WIDTH+30:
                self.player_shots.remove(b);continue
            for e in self.enemies[:]:
                if math.hypot(b["x"]-e["x"],b["y"]-e["y"])<e["r"]+b["r"]:
                    e["hp"]-=b["damage"]
                    if b in self.player_shots:self.player_shots.remove(b)
                    if e["hp"]<=0:self.kill_enemy(e)
                    break
        for b in self.enemy_shots[:]:
            b["x"]+=b["vx"]*dt;b["y"]+=b["vy"]*dt
            if b["y"]>HEIGHT+20:self.enemy_shots.remove(b)
            elif math.hypot(b["x"]-p["x"],b["y"]-p["y"])<23:
                self.enemy_shots.remove(b);self.hit_player()
        for fx in self.particles[:]:
            fx["x"]+=fx["vx"]*dt;fx["y"]+=fx["vy"]*dt;fx["life"]-=dt
            if fx["life"]<=0:self.particles.remove(fx)

    def draw_hud(self):
        # Slightly stronger score hierarchy; combat remains the visual focus.
        self.panel((22,18,430,126),CYAN,(3,12,25,228),14,1)
        self.text("MISSION SCORE",(46,31),MUTED,self.micro)
        self.text(f"{self.score:07d}",(44,57),WHITE,self.score_font)
        self.text(f"LIVES  {self.player['lives']}   ·   ROUND  {self.round_no}",(46,113),CYAN,self.small)
        self.panel((WIDTH-410,18,388,118),GOLD if self.sector==2 else CYAN,(3,12,25,218),14,1)
        self.fit_text(f"SECTOR 0{self.sector+1}  ·  {SECTORS[self.sector]['name']}",(WIDTH-385,35),340,WHITE,self.small,min_size=15)
        self.text(f"{int(self.round_left):02d}s  REMAINING",(WIDTH-385,77),GOLD,self.body)
        self.panel((22,HEIGHT-116,420,92),CYAN,(3,12,25,222),13,1)
        self.text("SHIELD INTEGRITY",(45,HEIGHT-101),MUTED,self.micro)
        pygame.draw.rect(self.canvas,(28,48,67),(45,HEIGHT-65,330,13),border_radius=6)
        ratio=clamp(self.player['shield']/5.2,0,1)
        if ratio>0:pygame.draw.rect(self.canvas,CYAN,(45,HEIGHT-65,int(330*ratio),13),border_radius=6)
        self.text(f"{int(ratio*100):03d}%",(385,HEIGHT-70),WHITE,self.small,True)
        self.panel((WIDTH-500,HEIGHT-148,478,124),GOLD,(3,12,25,232),14,1)
        abilities=(("A","J","SPREAD",CYAN,"50 PTS"),("3","K","EMP PULSE",GOLD,"250 PTS"),("2","L","VOID LANCE",(188,135,255),"500 PTS"))
        for i,(key,alias,label,color,threshold) in enumerate(abilities):
            cx=WIDTH-445+i*150
            self.panel((cx-61,HEIGHT-128,122,94),color,(7,17,32,245),10,2)
            self.text(f"{key} / {alias}",(cx,HEIGHT-113),WHITE,self.micro,True)
            self.fit_text(label,(cx,HEIGHT-82),108,color,self.micro,True,min_size=13)
            self.text(f"CHARGES {self.ability[key]}",(cx,HEIGHT-56),WHITE,self.micro,True)
            self.text(threshold,(cx,HEIGHT-35),MUTED,self.micro,True)

    def game_screen(self,dt,keys):
        self.background(dt,self.sector); self.update_game(dt,keys)
        for b in self.player_shots:
            bx,by=int(b['x']),int(b['y'])
            pygame.draw.line(self.canvas,(13,74,160),(bx,by+24),(bx,by-12),12)
            pygame.draw.line(self.canvas,(50,170,255),(bx,by+19),(bx,by-13),7)
            pygame.draw.line(self.canvas,(205,248,255),(bx,by+13),(bx,by-15),2)
        for b in self.enemy_shots:
            bx,by=int(b['x']),int(b['y'])
            pygame.draw.circle(self.canvas,(90,12,38),(bx,by),13)
            pygame.draw.circle(self.canvas,(235,40,82),(bx,by),8)
            pygame.draw.circle(self.canvas,(255,190,205),(bx,by),3)
        for e in self.enemies:
            col=RED if e['kind'] in ('ELITE','BRUTE') else (255,139,75)
            enemy_variant={"SCOUT":0,"RAIDER":1,"HUNTER":2,"BRUTE":1,"ELITE":3}.get(e["kind"],0)
            self.ship_art((int(e['x']),int(e['y'])),.55 if e['kind']!='ELITE' else 1.0,col,True,enemy_variant)
            if e['maxhp']>3:
                bw= e['r']*2; pygame.draw.rect(self.canvas,(30,35,48),(int(e['x']-bw/2),int(e['y']-e['r']-18),int(bw),5),border_radius=2)
                pygame.draw.rect(self.canvas,RED,(int(e['x']-bw/2),int(e['y']-e['r']-18),int(bw*max(0,e['hp']/e['maxhp'])),5),border_radius=2)
        for fx in self.particles:
            alpha=max(0,fx['life']/fx['max']); r=max(1,int(fx['r']*alpha)); pygame.draw.circle(self.canvas,fx['color'],(int(fx['x']),int(fx['y'])),r)
        p=self.player
        if self.emp_effect>0:
            pulse_progress=1.0-self.emp_effect/.72
            pulse_radius=int(min(430,pulse_progress*520))
            pygame.draw.circle(self.canvas,(255,190,72),(int(p["x"]),int(p["y"])),max(1,pulse_radius),5)
            pygame.draw.circle(self.canvas,(255,225,155),(int(p["x"]),int(p["y"])),max(1,int(pulse_radius*.88)),2)
        if self.lance_effect>0:
            beam_alpha=max(0.0,self.lance_effect/.82)
            beam_rect=pygame.Rect(int(p["x"]-72),0,144,max(1,int(p["y"]-25)))
            beam=pygame.Surface(beam_rect.size,pygame.SRCALPHA)
            pygame.draw.rect(beam,(120,75,255,int(70*beam_alpha)),beam.get_rect())
            pygame.draw.line(beam,(170,130,255,int(220*beam_alpha)),(72,beam_rect.height),(72,0),22)
            pygame.draw.line(beam,(245,235,255,int(255*beam_alpha)),(72,beam_rect.height),(72,0),5)
            self.canvas.blit(beam,beam_rect.topleft)
        if p['invuln']<=0 or int(p['invuln']*12)%2==0:
            if p['shield']>0:pygame.draw.circle(self.canvas,(70,205,255),(int(p['x']),int(p['y'])),58,3)
            self.ship_art((int(p['x']),int(p['y'])),.82,SHIPS[self.ship]['color'],False,list(SHIPS).index(self.ship))
        self.draw_hud()
        if self.scene_time<3.0 and not self.paused:
            self.panel((WIDTH//2-260,150,520,72),CYAN,(2,12,26,190),12,1)
            self.text(f"SECTOR 0{self.sector+1}  /  {SECTORS[self.sector]['name']}",(WIDTH//2,186),WHITE,self.body,True)
        if self.round_break>0:
            self.panel((430,350,740,180),GOLD,(4,10,24,225),18,2)
            self.text("SECTOR TRANSIT",(WIDTH//2,405),WHITE,self.heading,True)
            self.text("FLIGHT DATA PRESERVED  ·  NEXT WAVE INBOUND",(WIDTH//2,470),GOLD,self.small,True)
        if self.revive_pending>0:
            self.panel((390,300,820,250),RED,(24,4,14,245),20,2)
            self.text("REVIVE WINDOW",(WIDTH//2,365),WHITE,self.heading,True)
            self.text("SCAN YOUR REGISTERED RFID CARD NOW",(WIDTH//2,430),GOLD,self.body,True)
            self.text(f"TIME REMAINING  {self.revive_pending:0.1f}s",(WIDTH//2,485),MUTED,self.small,True)
        if self.paused:
            veil=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA);veil.fill((1,7,18,132));self.canvas.blit(veil,(0,0))
            self.panel((405,270,790,380),CYAN,(3,13,30,248),22,3)
            self.text("FLIGHT PAUSED",(WIDTH//2,335),WHITE,self.exit_title,True)
            self.text("MISSION SYSTEMS ON STANDBY",(WIDTH//2,392),CYAN,self.brand_sub,True)
            self.text("Your ship and mission data are safe while you are away.",(WIDTH//2,445),(202,218,236),self.small,True)
            self.text("SPACE  /  ESC  /  KEYPAD D  TO RESUME",(WIDTH//2,490),MUTED,self.menu_kicker,True)
            self.button((475,535,300,72),"RESUME MISSION",CYAN,True,self.menu_button)
            self.button((825,535,300,72),"RETURN TO HANGAR",GOLD,True,self.menu_button)

    def failed_screen(self,dt):
        self.background(dt,2)
        overlay=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA); overlay.fill((52,2,8,105)); self.canvas.blit(overlay,(0,0))
        cx=WIDTH//2
        pygame.draw.polygon(self.canvas,(255,64,72),[(cx,72),(cx-34,128),(cx,115),(cx+34,128)],2)
        self.text("MISSION FAILED",(cx,174),RED,self.title,True)
        pygame.draw.line(self.canvas,(255,57,70),(260,235),(1340,235),3)
        self.text("SHIP LOST  /  MISSION ENDED",(cx,270),(255,190,194),self.body,True)
        self.panel((120,330,650,300),RED,(14,4,10,222),14,2)
        self.text("FINAL TRANSMISSION",(158,358),RED,self.micro)
        self.fit_text("SHIP SIGNAL LOST",(445,455),570,WHITE,self.heading,True,min_size=28,bold=True)
        self.fit_text("ALL FLIGHT LIVES HAVE BEEN DEPLETED",(445,510),570,MUTED,self.small,True,min_size=17)
        self.panel((830,330,650,300),RED,(12,4,10,238),14,2)
        self.text("RUN STATISTICS",(868,358),RED,self.micro)
        stats=(("FINAL SCORE",f"{self.score:07d}"),("SECTOR REACHED",f"{self.sector+1:02d} / 03"),("HOSTILES DESTROYED",str(self.kills)),("TIME SURVIVED",f"{int(self.elapsed)//60:02d}:{int(self.elapsed)%60:02d}"))
        for i,(label,value) in enumerate(stats):
            yy=410+i*48
            self.text(label,(868,yy),MUTED,self.micro)
            self.right_text(value,1440,yy-3,WHITE,self.stat_value_font,250)
            if i<3: pygame.draw.line(self.canvas,(92,37,48),(868,yy+34),(1440,yy+34),1)
        self.button((350,690,390,76),"RETRY MISSION",RED)
        self.button((860,690,390,76),"RETURN TO HANGAR",CYAN)

    def victory_screen(self,dt):
        self.background(dt,2)
        overlay=pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA);overlay.fill((4,20,34,115));self.canvas.blit(overlay,(0,0))
        self.text("✦  MISSION COMPLETE  ✦",(WIDTH//2,220),GOLD,self.title,True)
        self.text("YOU SURVIVED THE VOID CORE",(WIDTH//2,295),WHITE,self.body,True)
        self.panel((300,365,1000,280),GOLD,(5,15,28,238),18,2)
        stats=(("FINAL SCORE",f"{self.score:07d}"),("HOSTILES DESTROYED",str(self.kills)),("ROUNDS SURVIVED",str(self.round_no)),("SECTORS CLEARED","3"))
        for i,(label,value) in enumerate(stats):
            col=i%2; row=i//2; xx=365+col*490; yy=410+row*112
            self.text(label,(xx,yy),MUTED,self.micro)
            self.text(value,(xx,yy+30),WHITE,self.heading)
        self.button((350,710,390,78),"▶  FLY AGAIN",GOLD)
        self.button((860,710,390,78),"⌂  MAIN MENU",CYAN)

    def records(self,dt):
        self.background(dt,0);self.draw_header("PILOT RECORDS","Flight archive  /  Highest recorded survival scores")
        self.panel((190,175,1220,610),CYAN,(3,13,28,235),18,2)
        self.text("RANK",(245,215),MUTED,self.micro)
        self.text("PILOT CALLSIGN",(365,215),MUTED,self.micro)
        self.text("BEST SCORE",(900,215),MUTED,self.micro)
        self.text("RECORD STATUS",(1120,215),MUTED,self.micro)
        pygame.draw.line(self.canvas,(50,105,145),(225,245),(1375,245),2)
        rows=database.leaderboard(10)
        if not rows:
            self.text("NO FLIGHT RECORDS YET",(WIDTH//2,430),WHITE,self.heading,True)
            self.text("COMPLETE A RUN TO ENTER THE PILOT ARCHIVE",(WIDTH//2,485),MUTED,self.small,True)
        for i,row in enumerate(rows):
            y=265+i*47
            if i==0:self.panel((218,y-8,1164,40),GOLD,(42,30,12,185),8,1)
            elif i%2==0:pygame.draw.rect(self.canvas,(7,24,42),(218,y-8,1164,40),border_radius=7)
            self.text(f"{i+1:02d}",(250,y),GOLD if i==0 else MUTED,self.small)
            self.text(row['name'][:22],(365,y),WHITE,self.small)
            self.text(f"{row['best_score']:07d}",(900,y),CYAN,self.small)
            self.text("TOP PILOT" if i==0 else "ARCHIVED",(1120,y),GOLD if i==0 else MUTED,self.micro)
        self.button((620,790,360,65),"BACK TO MENU")
        self.text("LOCAL PILOT DATABASE  ·  RECORDS STORED ON THIS COMPUTER",(WIDTH//2,865),MUTED,self.micro,True)

    def controls(self,dt):
        self.background(dt,0);self.draw_header("FLIGHT CONTROLS","Keyboard fallback and Arduino controller mapping")
        self.panel((200,180,1200,610),CYAN,(3,13,28,235),18,2)
        rows=[("MOVEMENT","Joystick · WASD · Arrow keys"),("AUTOMATIC FIRE","Always active during combat"),("SPREAD VOLLEY","Keypad A · Keyboard J · 50-point charge · up to 3 stored"),("EMP PULSE","Keypad 3 · Keyboard K · 250-point charge · 1 stored"),("VOID LANCE","Keypad 2 · Keyboard L · 500-point charge · 1 stored"),("PAUSE / RESUME","Keypad D · Space · Escape"),("RFID PROFILE","Scan registered card during pilot login")]
        for i,(a,b) in enumerate(rows):
            y=225+i*70
            if i%2==0:pygame.draw.rect(self.canvas,(7,25,44),(225,y-10,1150,56),border_radius=8)
            self.text(a,(260,y),CYAN,self.small)
            self.text(b,(610,y),WHITE,self.body)
        self.button((620,790,360,65),"BACK TO MENU")
        self.text("UNO R3  ·  115200 BAUD  ·  KEYBOARD INPUT REMAINS AVAILABLE",(WIDTH//2,865),MUTED,self.micro,True)

    def settings(self,dt):
        self.background(dt,0); self.draw_header("SYSTEM SETTINGS","Configure display, gameplay and controller preferences.")
        self.panel((220,190,1160,570),CYAN,(4,15,30,232),18,2)
        tabs=[("DISPLAY",(265,225,245,58)),("CONTROLS",(525,225,245,58)),("GAMEPLAY",(785,225,245,58))]
        for label,rect in tabs:self.button(rect,label,GOLD if self.settings_tab==label else CYAN,True,self.small)
        if self.settings_tab=="DISPLAY":
            self.text("DISPLAY MODE",(320,340),MUTED,self.small)
            self.button((320,385,300,62),"FULLSCREEN  ·  F11",CYAN,True,self.small)
            self.button((650,385,300,62),"WINDOWED  ·  F10",CYAN,True,self.small)
            self.text("RENDER SCALE",(320,490),MUTED,self.small)
            self.text("16:9 FIXED LOGICAL CANVAS  ·  ASPECT RATIO PRESERVED",(320,530),WHITE,self.body)
            self.text("TARGET FRAME RATE",(320,595),MUTED,self.small)
            self.text("60 FPS  ·  PRE-SCALED BACKGROUNDS AND CACHED SHIP SPRITES",(320,635),CYAN,self.small)
        elif self.settings_tab=="CONTROLS":
            rows=[("MOVEMENT","Arduino joystick · WASD · Arrow keys"),("AUTOMATIC FIRE","Always active during combat"),("SPREAD VOLLEY","Keypad A · Keyboard J · 50 points · up to 3 charges"),("EMP PULSE","Keypad 3 · Keyboard K · 250 points · 1 charge"),("VOID LANCE","Keypad 2 · Keyboard L · 500 points · 1 charge"),("PAUSE / RESUME","Joystick press · Keypad D · Space / Escape"),("PILOT ID","RC522 registered card · Guest mode remains available")]
            for i,(a,b) in enumerate(rows):
                yy=315+i*49;self.text(a,(320,yy),CYAN,self.micro);self.text(b,(600,yy),WHITE,self.small)
        else:
            self.text("COMBAT ASSIST",(320,345),MUTED,self.small)
            self.text("AUTOMATIC FIRE  ·  ENABLED",(320,390),WHITE,self.body)
            self.text("DIFFICULTY",(320,475),MUTED,self.small)
            self.text("PROGRESSIVE  ·  THREE SECTORS  ·  SIX 90-SECOND ROUNDS",(320,520),WHITE,self.body)
            self.text("REGISTERED PILOT BENEFITS",(320,590),GOLD,self.small)
            self.text("CAPPED STAT BONUSES  ·  ONE RFID REVIVE PER RUN",(320,630),WHITE,self.small)
        self.text("CONTROLLER STATUS",(320,690),MUTED,self.micro)
        self.text(self.hw.status[:72],(570,690),CYAN,self.micro)
        self.button((650,735,300,65),"BACK TO MENU",CYAN)

    def process_hardware(self):
        self.hw.poll()
        joy_button=bool(self.hw.joy[2])
        if self.scene=="game" and joy_button and not self.last_joy_button:self.paused=not self.paused
        self.last_joy_button=joy_button
        for card in self.hw.take_cards():
            card=norm_uid(card)
            if card!=REGISTERED_UID:self.toast_msg("CARD NOT REGISTERED  ·  GUEST ACCESS IS STILL AVAILABLE");continue
            if self.scene=="game" and self.revive_pending>0 and not self.revive_used:
                self.revive_used=True
                self.revive_pending=0.0
                self.revive_prompt=False
                self.player["lives"]=1
                self.player["shield"]=5.0
                self.player["invuln"]=4.0
                self.toast_msg("RFID REVIVE ACCEPTED  ·  +1 LIFE / TEMPORARY SHIELD")
            elif self.scene=="login":
                self.pending_uid=card;self.uid=card;self.pilot=database.ensure_pilot(card)
                if not self.name_edit.strip():self.name_edit=self.pilot['name']
                self.toast_msg("REGISTERED PILOT IDENTIFIED")
            else:
                self.toast_msg("RFID LOGIN IS AVAILABLE FROM THE PILOT LOGIN SCREEN")
        for key in self.hw.take_keys():
            if self.scene=="game":
                if key in self.ability:self.use_ability(key)
                elif key=="D":self.paused=not self.paused
            elif self.scene=="login" and key=="#":self.continue_login()
            elif self.scene=="ship" and key in ("A","B","C","D"):
                self.ship_index=(self.ship_index+(-1 if key in ("A","C") else 1))%4

    def continue_login(self):
        if self.pending_uid:
            self.uid=self.pending_uid;self.pilot=database.ensure_pilot(self.uid)
            self.name=(self.name_edit.strip() or self.pilot['name'])[:18];database.rename_pilot(self.uid,self.name)
        else:
            self.uid=None;self.name=self.name_edit.strip()[:18]
        if self.name:self.scene="ship";self.scene_time=0

    def activate_ship(self):
        self.ship=list(SHIPS)[self.ship_index]
        if SHIPS[self.ship]['rfid'] and not self.uid:self.toast_msg("ECLIPSE IS RESERVED FOR REGISTERED PILOTS");return
        self.start_run()

    def activate_menu_item(self,index):
        if index==0:
            self.scene="login";self.name_edit="";self.uid=None;self.pending_uid=None;self.pilot=None
        elif index==1:
            if self.suspended:self.scene="game";self.paused=False;self.suspended=False
            elif self.name:self.scene="ship"
            else:self.toast_msg("NO SUSPENDED FLIGHT  ·  START A NEW MISSION")
        elif index==2:self.scene="records"
        elif index==3:self.scene="settings";self.settings_tab="DISPLAY"
        elif index==4:self.scene="exit_confirm"

    def map_mouse(self, pos):
        ww,wh=self.window.get_size(); scale=min(ww/WIDTH,wh/HEIGHT)
        draw_w,draw_h=WIDTH*scale,HEIGHT*scale
        off_x=(ww-draw_w)/2; off_y=(wh-draw_h)/2
        return (int((pos[0]-off_x)/scale),int((pos[1]-off_y)/scale))

    def handle_event(self,event):
        if event.type==pygame.QUIT:self.running=False
        elif event.type==pygame.VIDEORESIZE and not self.fullscreen:
            self.window=pygame.display.set_mode((max(900,event.w),max(540,event.h)),pygame.RESIZABLE)
        elif event.type==pygame.KEYDOWN:
            if event.key==pygame.K_F11:
                self.fullscreen=not self.fullscreen;self.window=pygame.display.set_mode((0,0),pygame.FULLSCREEN) if self.fullscreen else pygame.display.set_mode((1280,720),pygame.RESIZABLE)
            elif event.key==pygame.K_F10:self.fullscreen=False;self.window=pygame.display.set_mode((1280,720),pygame.RESIZABLE)
            elif event.key==pygame.K_ESCAPE:
                if self.scene=="game":self.paused=not self.paused
                elif self.scene=="menu":self.scene="exit_confirm"
                elif self.scene=="exit_confirm":self.scene="menu"
                elif self.scene in ("login","ship","records","controls","settings"):self.scene="menu"
                elif self.scene in ("failed","victory"):self.scene="menu"
                else:self.running=False
            elif self.scene=="menu":
                if event.key in (pygame.K_UP,pygame.K_w):self.menu_index=(self.menu_index-1)%5
                elif event.key in (pygame.K_DOWN,pygame.K_s):self.menu_index=(self.menu_index+1)%5
                elif event.key in (pygame.K_RETURN,pygame.K_SPACE):self.activate_menu_item(self.menu_index)
            elif self.scene=="exit_confirm":
                if event.key in (pygame.K_RETURN,pygame.K_y):self.running=False
                elif event.key in (pygame.K_BACKSPACE,pygame.K_n):self.scene="menu"
            elif self.scene=="login":
                if event.key==pygame.K_BACKSPACE:self.name_edit=self.name_edit[:-1]
                elif event.key==pygame.K_RETURN:self.continue_login()
                elif event.unicode.isprintable() and len(self.name_edit)<18 and event.unicode not in "\r\n":self.name_edit+=event.unicode
            elif self.scene=="ship":
                if event.key in (pygame.K_LEFT,pygame.K_a):self.ship_index=(self.ship_index-1)%4
                elif event.key in (pygame.K_RIGHT,pygame.K_d):self.ship_index=(self.ship_index+1)%4
                elif event.key==pygame.K_RETURN:self.activate_ship()
            elif self.scene=="game":
                if event.key in (pygame.K_SPACE,pygame.K_ESCAPE):self.paused=not self.paused
                elif event.key==pygame.K_j:self.use_ability("A")
                elif event.key==pygame.K_k:self.use_ability("3")
                elif event.key==pygame.K_l:self.use_ability("2")
        elif event.type==pygame.MOUSEMOTION:
            self.mouse_pos=self.map_mouse(event.pos)
            if self.scene=="menu":
                for i,(rect,label) in enumerate(self.menu_buttons):
                    if rect.collidepoint(self.mouse_pos):
                        self.menu_index=i
                        break
        elif event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
            pos=self.map_mouse(event.pos)
            if self.scene=="menu":
                for i,(r,label) in enumerate(self.menu_buttons):
                    if r.collidepoint(pos):
                        self.menu_index=i
                        self.activate_menu_item(i)
                        break
            elif self.scene=="exit_confirm":
                if pygame.Rect(470,555,300,76).collidepoint(pos):self.running=False
                elif pygame.Rect(830,555,300,76).collidepoint(pos):self.scene="menu"
            elif self.scene=="login":
                if pygame.Rect(230,625,400,76).collidepoint(pos) and self.name_edit.strip() and not self.pending_uid:self.continue_login()
                elif self.pending_uid and pygame.Rect(955,635,430,66).collidepoint(pos):self.continue_login()
            elif self.scene=="ship":
                for i,r in enumerate(getattr(self,"ship_card_rects",[])):
                    if r.collidepoint(pos):self.ship_index=i;break
                if pygame.Rect(1030,700,370,72).collidepoint(pos):self.activate_ship()
            elif self.scene=="settings":
                if pygame.Rect(265,225,245,58).collidepoint(pos):self.settings_tab="DISPLAY"
                elif pygame.Rect(525,225,245,58).collidepoint(pos):self.settings_tab="CONTROLS"
                elif pygame.Rect(785,225,245,58).collidepoint(pos):self.settings_tab="GAMEPLAY"
                elif pygame.Rect(320,385,300,62).collidepoint(pos):
                    self.fullscreen=True;self.window=pygame.display.set_mode((0,0),pygame.FULLSCREEN)
                elif pygame.Rect(650,385,300,62).collidepoint(pos):
                    self.fullscreen=False;self.window=pygame.display.set_mode((1280,720),pygame.RESIZABLE)
                elif pygame.Rect(650,735,300,65).collidepoint(pos):self.scene="menu"
            elif self.scene in ("records","controls") and pygame.Rect(620,790,360,65).collidepoint(pos):self.scene="menu"
            elif self.scene=="game" and self.paused:
                if pygame.Rect(475,535,300,72).collidepoint(pos):self.paused=False
                elif pygame.Rect(825,535,300,72).collidepoint(pos):self.suspended=True;self.paused=True;self.scene="menu"
            elif self.scene in ("failed","victory"):
                if pygame.Rect(350,690,390,76).collidepoint(pos):self.scene="ship"
                elif pygame.Rect(860,690,390,76).collidepoint(pos):self.scene="menu"

    def render(self,dt,keys):
        self.scene_time+=dt;self.toast_time=max(0,self.toast_time-dt)
        if self.scene=="loading":self.loading(dt)
        elif self.scene=="menu":self.menu(dt)
        elif self.scene=="exit_confirm":self.exit_confirm(dt)
        elif self.scene=="login":self.login(dt)
        elif self.scene=="ship":self.ship_select(dt)
        elif self.scene=="game":self.game_screen(dt,keys)
        elif self.scene=="failed":self.failed_screen(dt)
        elif self.scene=="victory":self.victory_screen(dt)
        elif self.scene=="records":self.records(dt)
        elif self.scene=="controls":self.controls(dt)
        elif self.scene=="settings":self.settings(dt)
        if self.scene not in ("failed","victory"):self.draw_toast()
        ww,wh=self.window.get_size();scale=min(ww/WIDTH,wh/HEIGHT);size=(int(WIDTH*scale),int(HEIGHT*scale))
        frame=pygame.transform.smoothscale(self.canvas,size) if size!=(WIDTH,HEIGHT) else self.canvas;self.window.fill((0,0,0));self.window.blit(frame,((ww-size[0])//2,(wh-size[1])//2))
        if self.show_fps:
            fps_label=self.micro.render(f"{self.clock.get_fps():.0f} FPS",True,(120,220,255));self.window.blit(fps_label,(12,10))
        pygame.display.flip()

    def run(self):
        try:
            while self.running:
                dt=min(self.clock.tick(FPS)/1000,.04);self.process_hardware()
                for event in pygame.event.get():self.handle_event(event)
                self.render(dt,pygame.key.get_pressed())
        finally:
            self.hw.close();pygame.quit()

def run_game():
    Game().run()

if __name__=="__main__":run_game()
