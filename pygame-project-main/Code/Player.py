import pygame
from Support import import_folder
from Settings import *
from Entity import Entity
from End import *
import os, sys
from wrist import WristController

# ===== ตั้งค่าพอร์ตของ micro:bit ตรงนี้ (ดูเลข COM ใน Device Manager) =====
LEFT_PORT = "COM6"  # ข้อมือซ้าย = เดิน
RIGHT_PORT = "COM9"  # ข้อมือขวา = โจมตี/เวท  <-- เปลี่ยนเป็นเลข COM จริงของบอร์ดที่สอง
PATIENT_ID = "P001"
# =========================================================================

# This is for file importing but is in Main.py anyways
os.chdir(os.path.dirname(os.path.abspath(__file__)))


class Player(Entity):
    def __init__(
        self, pos, groups, obstacle_sprites, create_attack, destroy_attack, create_magic
    ):
        super().__init__(groups)

        self.ends = Ends()

        self.image = pygame.image.load("../Graphics/Test/Player.png").convert_alpha()
        self.rect = self.image.get_rect(topleft=pos)
        self.hitbox = self.rect.inflate(-6, HITBOX_OFFSET["player"])

        # Graphics Setup
        self.import_player_assets()
        self.status = "down"

        # Movement
        self.attacking = False
        self.attack_cooldown = 400
        self.attack_time = None

        self.obstacle_sprites = obstacle_sprites

        # Weapon
        self.create_attack = create_attack
        self.destroy_attack = destroy_attack
        self.weapon_index = 0
        self.weapon = list(weapon_data.keys())[self.weapon_index]
        self.can_switch_weapon = True
        self.weapon_switch_time = None
        self.switch_duration_cooldown = 200

        # Magic
        self.create_magic = create_magic
        self.magic_index = 0
        self.magic = list(magic_data.keys())[self.magic_index]
        self.can_switch_magic = True
        self.magic_switch_time = None

        # Stats
        self.stats = {"health": 100, "energy": 60, "attack": 10, "magic": 4, "speed": 5}
        self.max_stats = {
            "health": 300,
            "energy": 140,
            "attack": 20,
            "magic": 10,
            "speed": 10,
        }
        self.upgrade_cost = {
            "health": 100,
            "energy": 100,
            "attack": 100,
            "magic": 100,
            "speed": 100,
        }
        self.health = self.stats["health"]
        self.energy = self.stats["energy"]
        self.exp = 0
        self.speed = self.stats["speed"]

        # Damage Timer
        self.vulnerable = True
        self.hurt_time = None
        self.invulnerability_duration = 500

        # Import Sound
        self.weapon_attack_sound = pygame.mixer.Sound("../Audio/Sword.wav")
        self.weapon_attack_sound.set_volume(0.2)

        # micro:bit สองข้าง (log แยกไฟล์ต่อข้าง: P001_L_*, P001_R_*)
        self.wrist_l = WristController(LEFT_PORT, patient_id=f"{PATIENT_ID}_L")
        self.wrist_r = WristController(RIGHT_PORT, patient_id=f"{PATIENT_ID}_R")
        self.wrist_l.calibrate()
        self.wrist_r.calibrate()
        self._r_prev = (0, 0)  # ทิศของข้อมือขวาในเฟรมก่อนหน้า (ไว้จับจังหวะเริ่มเอียง)

    def import_player_assets(self):
        character_path = "../Graphics/Player/"
        self.animations = {
            "up": [],
            "down": [],
            "left": [],
            "right": [],
            "right_idle": [],
            "left_idle": [],
            "up_idle": [],
            "down_idle": [],
            "right_attack": [],
            "left_attack": [],
            "up_attack": [],
            "down_attack": [],
        }

        for animation in self.animations.keys():
            full_path = character_path + animation
            self.animations[animation] = import_folder(full_path)

    def input(self):
        # อ่านทั้งสองบอร์ดทุกเฟรม (แม้กำลังโจมตี)
        self.wrist_l.update()
        self.wrist_r.update()

        # ข้อมือซ้าย = เดิน
        dx, dy = self.wrist_l.direction

        # ข้อมือขวา = ทำงานตอน "เริ่มเอียง" ไม่ใช่ตอนเอียงค้างไว้
        #   เอียงขวา = โจมตี, เอียงซ้าย = เวท, ก้ม = สลับอาวุธ, เงย = สลับเวท
        rx, ry = self.wrist_r.direction
        px, py = self._r_prev
        self._r_prev = (rx, ry)
        r_attack = rx == 1 and px != 1
        r_magic = rx == -1 and px != -1
        r_switch_weapon = ry == 1 and py != 1
        r_switch_magic = ry == -1 and py != -1

        # ปุ่ม A/B บนบอร์ดทั้งสอง (ใช้สำรอง) อ่านให้ครบทุกตัวเพื่อเคลียร์สถานะ
        a_l = self.wrist_l.take_attack()
        a_r = self.wrist_r.take_attack()
        m_l = self.wrist_l.take_magic()
        m_r = self.wrist_r.take_magic()
        wrist_attack = a_l or a_r or r_attack
        wrist_magic = m_l or m_r or r_magic

        if not self.attacking:
            keys = pygame.key.get_pressed()

            # Movement Input
            if keys[pygame.K_UP] or keys[pygame.K_w] or dy == -1:
                self.direction.y = -1
                self.status = "up"
            elif keys[pygame.K_DOWN] or keys[pygame.K_s] or dy == 1:
                self.direction.y = 1
                self.status = "down"
            else:
                self.direction.y = 0

            if keys[pygame.K_RIGHT] or keys[pygame.K_d] or dx == 1:
                self.direction.x = 1
                self.status = "right"
            elif keys[pygame.K_LEFT] or keys[pygame.K_a] or dx == -1:
                self.direction.x = -1
                self.status = "left"
            else:
                self.direction.x = 0

            # Attack / Magic จาก micro:bit
            if wrist_attack:
                self.attacking = True
                self.attack_time = pygame.time.get_ticks()
                self.create_attack()
                self.weapon_attack_sound.play()

            if wrist_magic and not self.attacking:
                self.attacking = True
                self.attack_time = pygame.time.get_ticks()
                style = list(magic_data.keys())[self.magic_index]
                strength = (
                    list(magic_data.values())[self.magic_index]["strength"]
                    + self.stats["magic"]
                )
                cost = list(magic_data.values())[self.magic_index]["cost"]
                self.create_magic(style, strength, cost)

            # Attack / Magic จากคีย์บอร์ดและเมาส์
            for event in pygame.event.get():
                if keys[pygame.K_SPACE] or (
                    event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                ):
                    self.attacking = True
                    self.attack_time = pygame.time.get_ticks()
                    self.create_attack()
                    self.weapon_attack_sound.play()

                if keys[pygame.K_LCTRL] or (
                    event.type == pygame.MOUSEBUTTONDOWN and event.button == 3
                ):
                    self.attacking = True
                    self.attack_time = pygame.time.get_ticks()
                    style = list(magic_data.keys())[self.magic_index]
                    strength = (
                        list(magic_data.values())[self.magic_index]["strength"]
                        + self.stats["magic"]
                    )
                    cost = list(magic_data.values())[self.magic_index]["cost"]
                    self.create_magic(style, strength, cost)

            # สลับอาวุธ / เวท
            if (keys[pygame.K_q] or r_switch_weapon) and self.can_switch_weapon:
                self.can_switch_weapon = False
                self.weapon_switch_time = pygame.time.get_ticks()
                self.weapon_index = (self.weapon_index + 1) % len(weapon_data)
                self.weapon = list(weapon_data.keys())[self.weapon_index]

            if (keys[pygame.K_e] or r_switch_magic) and self.can_switch_magic:
                self.can_switch_magic = False
                self.magic_switch_time = pygame.time.get_ticks()
                self.magic_index = (self.magic_index + 1) % len(magic_data)
                self.magic = list(magic_data.keys())[self.magic_index]

    def get_status(self):

        # Idle Status
        if self.direction.x == 0 and self.direction.y == 0:
            if not "idle" in self.status and not "attack" in self.status:
                self.status = self.status + "_idle"

        if self.attacking:
            self.direction.x = 0
            self.direction.y = 0
            if not "attack" in self.status:
                if "idle" in self.status:
                    self.status = self.status.replace("_idle", "_attack")
                else:
                    self.status = self.status + "_attack"
        else:
            if "attack" in self.status:
                self.status = self.status.replace("_attack", "")

    def cooldowns(self):
        current_time = pygame.time.get_ticks()

        if self.attacking and self.attack_time is not None:
            if (
                current_time - self.attack_time
                >= self.attack_cooldown + weapon_data[self.weapon]["cooldown"]
            ):
                self.attacking = False
                self.destroy_attack()

        if not self.can_switch_weapon and self.weapon_switch_time is not None:
            if current_time - self.weapon_switch_time >= self.switch_duration_cooldown:
                self.can_switch_weapon = True

        if not self.can_switch_magic and self.magic_switch_time is not None:
            if current_time - self.magic_switch_time >= self.switch_duration_cooldown:
                self.can_switch_magic = True

        if not self.vulnerable and self.hurt_time is not None:
            if current_time - self.hurt_time >= self.invulnerability_duration:
                self.vulnerable = True

    def animate(self):
        animation = self.animations[self.status]

        # Loop over the frame index
        self.frame_index += self.animation_speed
        if self.frame_index >= len(animation):
            self.frame_index = 0

        # Set the image
        self.image = animation[int(self.frame_index)]
        self.rect = self.image.get_rect(center=self.hitbox.center)

        # Flicker
        if not self.vulnerable:
            alpha = self.wave_value()
            self.image.set_alpha(alpha)
        else:
            self.image.set_alpha(255)

    def get_full_weapon_damage(self):
        base_damage = self.stats["attack"]
        weapon_damage = weapon_data[self.weapon]["damage"]
        return base_damage + weapon_damage

    def get_full_magic_damage(self):
        base_damage = self.stats["magic"]
        spell_damage = magic_data[self.magic]["strength"]
        return base_damage + spell_damage

    def get_value_by_index(self, index):
        return list(self.stats.values())[index]

    def close_wrists(self):
        """บันทึกสรุปและปิดพอร์ตของ micro:bit ทั้งสองข้าง"""
        self.wrist_l.close()
        self.wrist_r.close()

    def player_death(self):
        if self.health <= 0:
            self.close_wrists()
            sys.exit()

    def get_cost_by_index(self, index):
        return list(self.upgrade_cost.values())[index]

    def energy_recovery(self):
        if self.energy < self.stats["energy"]:
            self.energy += 0.01 * self.stats["magic"]
        else:
            self.energy = self.stats["energy"]

    def update(self):
        self.input()
        self.cooldowns()
        self.get_status()
        self.animate()
        self.move(self.stats["speed"])
        self.energy_recovery()
        if self.player_death():
            return
