import pygame, sys
from Settings import *
from Level import Level
from MainMenu import MainMenu
from End import *
from Instructions import Instructions
import os

# This is for file (images specifically) importing (This line changes the directory to where the project is saved)
os.chdir(os.path.dirname(os.path.abspath(__file__)))


class Game:
    def __init__(self):
        

        # General setup
        pygame.init()
        pygame.mixer.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGTH))
        pygame .display.set_caption("Zelda with Python")
        pygame_icon = pygame.image.load("../Graphics/Test/Player.png")
        pygame.display.set_icon(pygame_icon)
        self.clock = pygame.time.Clock()

        self.menu = MainMenu()
        self.instructions = Instructions()
        self.level = Level()
        self.ends = Ends()
        self.current_page = "main_menu"

        # Music
        main_sound = pygame.mixer.Sound("../Audio/Main.ogg")
        main_sound.set_volume(0.5)
        main_sound.play(loops = -1)

    def run(self):
        while True:
            
            if self.current_page == "main_menu":
                self.current_page = self.menu.show(self.screen)
            elif self.current_page == "instructions":
                self.instructions.draw(self.screen)
            elif self.current_page == "play":
                self.level.run()
            elif self.current_page == "end":
                self.ends.draw(self.screen)
                
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.level.player.close_wrists()
                    pygame.quit()
                    sys.exit()
                    
                if event.type == pygame.KEYDOWN:
                    if self.current_page == "main_menu":
                        self.handle_main_menu_input(event)
                    elif self.current_page == "instructions":
                        self.handle_instructions_input(event)
                    elif self.current_page == "play":
                        self.handle_play_input(event)
            
            pygame.display.update()
            self.clock.tick(FPS)

    def handle_main_menu_input(self, event):
        if event.key == pygame.K_p:
            self.current_page = "play"
        elif event.key == pygame.K_i:
            self.current_page = "instructions"

    def handle_instructions_input(self, event):
        if event.key == pygame.K_b:
            self.current_page = "main_menu"

    def handle_play_input(self, event):
        if event.key == pygame.K_m:
            self.level.toggle_menu()
            

    def handle_end_screen(self,event):
        self.current_page = "end"

if __name__ == "__main__":
    game = Game()
    game.run()
