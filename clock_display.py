# -*- coding: utf-8 -*-
"""
Анимация смены символов в стиле "рулон" / одометра: когда наступает новая
секунда (или минута/час), старый символ уезжает вверх и исчезает, а новый
въезжает снизу на его место. Никакого общего "подпрыгивания" всей строки —
анимируется только то, что реально поменялось.
"""
import pygame

SLIDE_DURATION = 0.32  # секунды на одну смену символа


def _ease_out_cubic(t):
    return 1 - (1 - t) ** 3


class _CharSlot:
    __slots__ = ("ch", "prev_ch", "anim_start")

    def __init__(self, ch):
        self.ch = ch
        self.prev_ch = ch
        self.anim_start = None

    def set_char(self, ch, now_t, animate):
        if ch == self.ch:
            return
        if animate:
            self.prev_ch = self.ch
            self.ch = ch
            self.anim_start = now_t
        else:
            self.ch = ch
            self.prev_ch = ch
            self.anim_start = None

    def progress(self, now_t):
        if self.anim_start is None:
            return 1.0
        t = (now_t - self.anim_start) / SLIDE_DURATION
        if t >= 1.0:
            self.anim_start = None
            return 1.0
        return t


class SlidingText:
    """Строка, каждый символ которой умеет анимированно 'скатываться' при смене."""

    def __init__(self):
        self.slots = []

    def update(self, text, now_t, animate=True):
        if len(text) != len(self.slots):
            # длина строки поменялась (например 12ч -> 9ч без ведущего нуля) -
            # проще пересоздать слоты без анимации, чем городить сдвиги индексов
            self.slots = [_CharSlot(c) for c in text]
            return
        for slot, ch in zip(self.slots, text):
            slot.set_char(ch, now_t, animate)

    def draw(self, surface, font, color, center_x, top_y, now_t):
        """Рисует строку по центру (center_x) начиная с top_y. Возвращает Rect."""
        if not self.slots:
            return pygame.Rect(center_x, top_y, 0, 0)

        widths = [font.size(slot.ch)[0] for slot in self.slots]
        total_w = sum(widths)
        line_h = font.get_height()
        x = center_x - total_w // 2
        start_x = x

        prev_clip = surface.get_clip()

        for slot, w in zip(self.slots, widths):
            p = slot.progress(now_t)
            cell = pygame.Rect(x, top_y, w, line_h)

            if p >= 1.0:
                ch_surf = font.render(slot.ch, True, color)
                surface.blit(ch_surf, (x, top_y))
            else:
                eased = _ease_out_cubic(p)
                old_surf = font.render(slot.prev_ch, True, color)
                new_surf = font.render(slot.ch, True, color)

                surface.set_clip(cell)
                old_y = top_y - eased * line_h          # старый символ уезжает вверх
                new_y = top_y + line_h - eased * line_h  # новый въезжает снизу
                surface.blit(old_surf, (x, old_y))
                surface.blit(new_surf, (x, new_y))
                surface.set_clip(prev_clip)

            x += w

        return pygame.Rect(start_x, top_y, total_w, line_h)
