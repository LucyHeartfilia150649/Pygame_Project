import pygame

# กำหนดสี
black = (0, 0, 0)

def draw_text(text, font, color, surface, x, y):
    text_obj = font.render(text, True, color)
    text_rect = text_obj.get_rect()
    text_rect.topleft = (x, y)
    surface.blit(text_obj, text_rect)

class Button:
    def __init__(self, x, y, width, height, text, color, font):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.font = font

    def draw(self, surface):
        pygame.draw.rect(surface, self.color, self.rect)
        draw_text(self.text, self.font, black, surface, self.rect.x + 20, self.rect.y+4)

    def is_clicked(self, mouse_pos, click):
        if self.rect.collidepoint(mouse_pos):
            if click:
                return True
        return False
