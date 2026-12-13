"""Keyboard-accessible rounded game tiles for the library."""
import tkinter as tk
import textwrap


class GameCard(tk.Canvas):
    def __init__(self, parent, title, system, selected, activate, colors):
        super().__init__(parent, width=220, height=142, bg=colors['background'],
                         highlightthickness=2, highlightbackground=colors['background'],
                         highlightcolor=colors['accent'], takefocus=True, cursor='hand2')
        self.title, self.system = title, system
        self.choose, self.activate, self.colors = selected, activate, colors
        self.selected = False
        self.hovered = False
        self.bind('<Configure>', lambda _: self.draw())
        self.bind('<Enter>', lambda _: self.set_hover(True))
        self.bind('<Leave>', lambda _: self.set_hover(False))
        self.bind('<Button-1>', self.click)
        self.bind('<Double-Button-1>', self.open_game)
        self.bind('<Return>', self.open_game)
        self.bind('<space>', self.click)
        self.draw()

    def set_hover(self, value):
        self.hovered = value
        self.draw()

    def set_selected(self, value):
        self.selected = value
        self.draw()

    def click(self, event=None):
        self.focus_set()
        self.choose()
        return 'break'

    def open_game(self, event=None):
        self.choose()
        self.activate()
        return 'break'

    def draw(self):
        self.delete('all')
        width = max(self.winfo_width(), 40)
        height = max(self.winfo_height(), 40)
        if width <= 40:
            width = 220
        if height <= 40:
            height = 142
        c = self.colors
        fill = c['selected'] if self.selected else (c['surface_hover'] if self.hovered else c['surface'])
        outline = c['accent'] if self.selected else c['border']
        radius = 20
        points = (2, radius, 2, 2, radius, 2, width-radius, 2, width-2, 2,
                  width-2, radius, width-2, height-radius, width-2, height-2,
                  width-radius, height-2, radius, height-2, 2, height-2, 2, height-radius)
        self.create_polygon(points, smooth=True, splinesteps=24, fill=fill, outline=outline, width=1)
        self.create_oval(18, 17, 28, 27, fill=c['accent'], outline='')
        self.create_text(36, 16, text=self.system.upper(), fill=c['accent'], anchor='nw',
                         width=max(1, width-54), font=('TkDefaultFont', 9, 'bold'))
        self.create_text(18, 43, text=textwrap.shorten(self.title, width=55, placeholder='…'), fill=c['text'], anchor='nw',
                         width=max(1, width-36), font=('TkDefaultFont', 12, 'bold'))
        self.create_text(18, height-20, text='Selected · Enter to play' if self.selected else 'Select to play',
                         fill=c['muted'], anchor='sw', font=('TkDefaultFont', 9))
