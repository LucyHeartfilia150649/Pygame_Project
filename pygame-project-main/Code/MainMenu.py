import pygame
import sys
from Settings import *
from Button import Button, draw_text

class MainMenu:
    def __init__(self):
        self.white = (255, 255, 255)
        self.black = (0, 0, 0)
        self.red = (255, 0, 0)
        self.green = (0, 255, 0)
        self.font_path = os.path.join('..', 'font', 'THSarabunNew.ttf')
        self.titlefont = pygame.font.Font(self.font_path, 74)
        self.xsfont = pygame.font.Font(self.font_path, 24)
        self.small_font = pygame.font.Font(self.font_path, 36)
        self.buttons = [
        Button(50, 250, 200, 50, 'เริ่มเกม', self.white, self.small_font),
        Button(50, 350, 200, 50, 'คำแนะนำ', self.white, self.small_font),
        Button(50, 450, 200, 50, 'ออก', self.white, self.small_font)
        ]
        
    def show(self, screen):
        screen.fill(WATER_COLOR)
        draw_text('เกมบริหารกล้ามเนื้ออ่อนแรง', self.titlefont, self.white, screen, 50, 50)
        draw_text('กดปุ่ม', self.xsfont, self.black, screen, 50, screen.get_height() - 75)
        draw_text('P :เล่น I :วิธีการเล่น ', self.xsfont, self.black, screen, 50, screen.get_height() - 50)
        mx, my = pygame.mouse.get_pos()
        click = False
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                    
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    click = True

        for button in self.buttons:
            button.draw(screen)
            if button.is_clicked((mx, my), click):
                if button.text == 'เริ่มเกม':
                    print("Start Game button clicked!")
                    return 'play'
                elif button.text == 'คำแนะนำ':
                    print("instructions button clicked!")
                    return 'instructions'
                elif button.text == 'ออก':
                    pygame.quit()
                    sys.exit()

        pygame.display.update()
        return 'main_menu'
    