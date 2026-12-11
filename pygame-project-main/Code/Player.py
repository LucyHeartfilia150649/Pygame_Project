import pygame
from Support import import_folder
from Settings import *
from Entity import Entity
from End import *
import os, sys
from importlib import import_module

try:
    serial = import_module("serial")
except ImportError:
    serial = None

# This is for file importing but is in Main.py anyways
os.chdir(os.path.dirname(os.path.abspath(__file__)))

class Player(Entity):
    def __init__(self, pos, groups, obstacle_sprites, create_attack, destroy_attack, create_magic):
        super().__init__(groups)

        self.ends = Ends()

        self.serial_port = "COM7"
        self.baud_rate = 115200
        self.ser = None
        self.data = 0
        self.connect_serial(self.serial_port, self.baud_rate)

        self.serial_port_r = "COM8"
        self.baud_rate_r = 115200
        self.ser_r = None
        self.data_r = 0
        self.connect_serial(self.serial_port_r, self.baud_rate_r, True)

       


        self.image = pygame.image.load("../Graphics/Test/Player.png").convert_alpha()
        self.rect = self.image.get_rect(topleft = pos)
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
        self.max_stats = {"health": 300, "energy": 140, "attack": 20, "magic": 10, "speed": 10}
        self.upgrade_cost = {"health": 100, "energy": 100, "attack": 100, "magic": 100, "speed": 100}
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

    def import_player_assets(self):
        character_path = "../Graphics/Player/"
        self.animations = {
            "up": [], "down": [], "left": [], "right": [],
			"right_idle": [], "left_idle": [], "up_idle": [], "down_idle":[],
			"right_attack": [], "left_attack": [], "up_attack": [], "down_attack": []
        }

        for animation in self.animations.keys():
            full_path = character_path + animation
            self.animations[animation] = import_folder(full_path)

    def input(self):
        if not self.attacking:
            keys = pygame.key.get_pressed()
            if self.ser and self.ser.in_waiting > 0:
                self.data = self.ser.readline().decode('utf-8').strip()
                
            if self.ser_r and self.ser_r.in_waiting > 0:
                self.data_r = self.ser_r.readline().decode('utf-8').strip()
                

            # Movement Input
            if keys[pygame.K_UP] or keys[pygame.K_w] or self.data == "W":
                self.direction.y = -1
                self.status = "up"
            elif keys[pygame.K_DOWN]  or keys[pygame.K_s]  or self.data == "S":
                self.direction.y = 1
                self.status = "down"
            else:
                self.direction.y = 0

            if keys[pygame.K_RIGHT]  or keys[pygame.K_d]  or self.data == "D":
                self.direction.x = 1
                self.status = "right"
            elif keys[pygame.K_LEFT]  or keys[pygame.K_a]  or self.data == "A":
                self.direction.x = -1
                self.status = "left"
            else:
                self.direction.x = 0

            # Attack Input
            for event in pygame.event.get():
                if keys [pygame.K_SPACE] or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1) or self.data_r == "SPACE":
                    self.attacking = True
                    self.attack_time = pygame.time.get_ticks()
                    self.create_attack()
                    self.weapon_attack_sound.play()

                # Magic Input
                if keys [pygame.K_LCTRL] or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 3) or self.data_r == "CTRL":
                    self.attacking = True
                    self.attack_time = pygame.time.get_ticks()
                    style = list(magic_data.keys())[self.magic_index]
                    strength = list(magic_data.values())[self.magic_index]["strength"] + self.stats["magic"]
                    cost = list(magic_data.values())[self.magic_index]["cost"]
                    self.create_magic(style, strength, cost)

            if (keys [pygame.K_q] or self.data_r == "Q") and self.can_switch_weapon:
                self.can_switch_weapon = False
                self.weapon_switch_time = pygame.time.get_ticks()
                
                if self.weapon_index < len(list(weapon_data.keys())) - 1:
                    self.weapon_index += 1
                else:
                    self.weapon_index = 0
                self.weapon = list(weapon_data.keys())[self.weapon_index]

            if (keys [pygame.K_e] or self.data_r == "E") and self.can_switch_magic:
                self.can_switch_magic = False
                self.magic_switch_time = pygame.time.get_ticks()
                
                if self.magic_index < len(list(magic_data.keys())) - 1:
                    self.magic_index += 1
                else:
                    self.magic_index = 0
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
            if current_time - self.attack_time >= self.attack_cooldown + weapon_data[self.weapon]["cooldown"]:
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
        self.rect = self.image.get_rect(center = self.hitbox.center)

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

    def player_death(self):
        if self.health <= 0:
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
    
    def connect_serial(self, port, baud_rate, is_secondary=False):
        if serial is None:
            print("Failed to connect to serial: pyserial is not installed.")
            return

        try:
            ser = serial.Serial(port, baud_rate)
            if is_secondary:
                self.ser_r = ser
            else:
                self.ser = ser
            print(f"Connected to {port} at {baud_rate} baud.")
        except serial.SerialException as e:
            print(f"Failed to connect to {port}: {e}")