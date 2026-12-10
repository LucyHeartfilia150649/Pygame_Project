# End.py 
import pygame

class Ends:
    def __init__(self):
        self.font = pygame.font.Font(None, 36)
        self.title_text = self.font.render("End", True, (240, 128, 128))
        self.instructions_text = [
            self.font.render(" Use arrow keys to move.", True, (240, 128, 128)),
            self.font.render(" left hand.", True, (240, 128, 128)),
            self.font.render("1. move your wrist to the left.thecharacter will walk to the left.", True, (240, 128, 128)),
             self.font.render("2. move your wrist to the right.the character will walk to the right.", True, (240, 128, 128)),
             self.font.render("3. move yonr wrist upwards.the character moves forward.", True, (240, 128, 128)),
             self.font.render("4. move your wrist to the sile.the character will waik behind.", True, (240, 128, 128)),
             self.font.render(" forte.", True, (240, 128, 128)),
             self.font.render("1. move your wrist to the side.control the use fo weapons.", True, (240, 128, 128)),
             self.font.render("2. move your wrist to the right to control the release of the skin.", True, (240, 128, 128)),
             self.font.render("3. move your wrist to the left.controlling weapon changes.", True, (240, 128, 128)),
             self.font.render("4. move your wrist to the left.controlling weapon changes.", True, (240, 128, 128)),
             self.font.render("Press 'B' to go back", True, (240, 128, 128)),
             
        ]
        self.font.render(".", True, (240, 128, 128)),
        self.back_text = self.font.render("", True, (240, 128, 128))
        

    def draw(self, screen):
        screen.blit(self.title_text, (200, 100))
        for i, text in enumerate(self.instructions_text):
            screen.blit(text, (200, 150 + i * 50))
        screen.blit(self.back_text, (200, 350))
