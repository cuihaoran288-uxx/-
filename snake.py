#!/usr/bin/python3
"""A desktop Snake game for Tk."""

import os
import random
import tkinter as tk
from collections import deque
from pathlib import Path

COLS, ROWS, CELL = 20, 18, 26
WIDTH, HEIGHT = 856, 652
BOARD_X, BOARD_Y = 32, 130
BOARD_W, BOARD_H = COLS * CELL, ROWS * CELL
BG, PANEL, GRID = "#0d1515", "#142120", "#1b2b28"
INK, MUTED, LIME, CORAL = "#f2f6e9", "#a6b8ad", "#cafa73", "#fd936e"
FONT = "Noto Sans CJK SC"
MONO = "DejaVu Sans Mono"
DIRECTIONS = {
    "Up": (0, -1), "w": (0, -1),
    "Down": (0, 1), "s": (0, 1),
    "Left": (-1, 0), "a": (-1, 0),
    "Right": (1, 0), "d": (1, 0),
}


class Round:
    def __init__(self, direction=(1, 0)):
        dx, dy = direction
        self.body = deque((9 - dx * step, 12 - dy * step) for step in range(4))
        self.direction = direction
        self.turns = deque(maxlen=2)
        self.food = (16, 3)
        self.score = 0

    @property
    def level(self):
        return min(10, 1 + self.score // 50)

    def turn(self, direction):
        previous = self.turns[-1] if self.turns else self.direction
        opposite = (-previous[0], -previous[1])
        if len(self.turns) < self.turns.maxlen and direction not in (previous, opposite):
            self.turns.append(direction)

    def advance(self):
        if self.turns:
            self.direction = self.turns.popleft()
        x, y = self.body[0]
        dx, dy = self.direction
        head = (x + dx, y + dy)
        grows = head == self.food
        hx, hy = head
        if not (0 <= hx < COLS and 0 <= hy < ROWS):
            return "lost"
        if head in self.body and (grows or head != self.body[-1]):
            return "lost"
        self.body.appendleft(head)
        if not grows:
            self.body.pop()
            return "playing"

        self.score += 10
        occupied = set(self.body)
        free = [(x, y) for y in range(ROWS) for x in range(COLS) if (x, y) not in occupied]
        self.food = random.choice(free) if free else None
        return "playing" if free else "won"


class SnakeApp:
    def __init__(self, root, score_file):
        self.root = root
        self.score_file = score_file
        try:
            self.best = max(0, int(score_file.read_text().strip()))
        except (OSError, ValueError):
            self.best = 0

        self.round = Round()
        self.state = "ready"
        self.timer = None
        self.buttons = {}
        root.title("贪吃蛇 · SNAKE")
        root.configure(background=BG)
        root.resizable(False, False)
        x = max(0, (root.winfo_screenwidth() - WIDTH) // 2)
        y = max(0, (root.winfo_screenheight() - HEIGHT - 80) // 2)
        root.geometry(f"{WIDTH}x{HEIGHT}+{x}+{y}")
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg=BG, highlightthickness=0)
        self.canvas.pack()
        root.bind("<KeyPress>", self.keypress)
        self.canvas.bind("<Button-1>", self.click)
        self.canvas.bind("<Motion>", self.pointer)
        self.canvas.focus_set()
        self.render()

    def start(self, direction=(1, 0)):
        self.cancel_tick()
        self.round = Round(direction)
        self.state = "playing"
        self.render()
        self.schedule_tick()

    def primary_action(self):
        if self.state in ("playing", "paused"):
            self.toggle_pause()
        else:
            self.start()

    def toggle_pause(self):
        if self.state == "playing":
            self.state = "paused"
            self.cancel_tick()
            self.render()
        elif self.state == "paused":
            self.state = "playing"
            self.render()
            self.schedule_tick()

    def schedule_tick(self):
        self.timer = self.root.after(155 - (self.round.level - 1) * 10, self.tick)

    def cancel_tick(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None

    def tick(self):
        self.timer = None
        self.state = self.round.advance()
        if self.round.score > self.best:
            self.best = self.round.score
            try:
                self.score_file.parent.mkdir(parents=True, exist_ok=True)
                self.score_file.write_text(f"{self.best}\n")
            except OSError:
                pass
        self.render()
        if self.state == "playing":
            self.schedule_tick()

    def keypress(self, event):
        key = event.keysym
        if key in ("space", "Return"):
            self.primary_action()
        elif key == "Escape":
            self.toggle_pause()
        elif key.lower() == "r":
            self.start()
        else:
            direction = DIRECTIONS.get(key, DIRECTIONS.get(key.lower()))
            if direction is not None:
                if self.state == "ready":
                    self.start(direction)
                elif self.state == "playing":
                    self.round.turn(direction)

    def button_at(self, x, y):
        for (left, top, right, bottom), action in self.buttons.items():
            if left <= x <= right and top <= y <= bottom:
                return action
        return None

    def click(self, event):
        self.canvas.focus_set()
        action = self.button_at(event.x, event.y)
        if action is not None:
            action()

    def pointer(self, event):
        self.canvas.configure(cursor="hand2" if self.button_at(event.x, event.y) else "")

    def label(self, x, y, text, size, color=INK, *, anchor="w", font=FONT, bold=False):
        weight = "bold" if bold else "normal"
        self.canvas.create_text(x, y, text=text, fill=color, font=(font, -size, weight), anchor=anchor)

    def rounded(self, x1, y1, x2, y2, radius, color, outline=""):
        points = (
            x1 + radius, y1, x2 - radius, y1, x2, y1,
            x2, y1 + radius, x2, y2 - radius, x2, y2,
            x2 - radius, y2, x1 + radius, y2, x1, y2,
            x1, y2 - radius, x1, y1 + radius, x1, y1,
        )
        self.canvas.create_polygon(points, smooth=True, splinesteps=16, fill=color, outline=outline)

    def button(self, bounds, text, action, *, primary=True):
        left, top, right, bottom = bounds
        self.rounded(*bounds, 10, LIME if primary else "#21322e")
        self.label((left + right) / 2, (top + bottom) / 2, text, 15,
                   BG if primary else INK, anchor="center", bold=True)
        self.buttons[bounds] = action

    def draw_board(self):
        c = self.canvas
        x0, y0 = BOARD_X, BOARD_Y
        c.create_rectangle(x0 - 1, y0 - 1, x0 + BOARD_W + 1, y0 + BOARD_H + 1,
                           fill="#111d1b", outline="#395147")
        for column in range(1, COLS):
            x = x0 + column * CELL
            c.create_line(x, y0, x, y0 + BOARD_H, fill=GRID)
        for row in range(1, ROWS):
            y = y0 + row * CELL
            c.create_line(x0, y, x0 + BOARD_W, y, fill=GRID)

        if self.round.food is not None:
            fx, fy = self.round.food
            cx = x0 + fx * CELL + CELL / 2
            cy = y0 + fy * CELL + CELL / 2
            c.create_oval(cx - 10, cy - 10, cx + 10, cy + 10, fill="#56322a", outline="")
            c.create_polygon(cx, cy - 7, cx + 7, cy, cx, cy + 7, cx - 7, cy, fill=CORAL)
            c.create_oval(cx - 1, cy - 4, cx + 2, cy - 1, fill="#ffe5ce", outline="")

        for index, (column, row) in enumerate(self.round.body):
            x, y = x0 + column * CELL, y0 + row * CELL
            color = LIME if index == 0 else "#95c953" if index == 1 else "#6da641"
            self.rounded(x + 2, y + 2, x + CELL - 2, y + CELL - 2, 6, color)
            if index == 0:
                dx, dy = self.round.direction
                for side in (-1, 1):
                    ex = x + CELL / 2 + dx * 4 + dy * side * 4
                    ey = y + CELL / 2 + dy * 4 + dx * side * 4
                    c.create_oval(ex - 1.7, ey - 1.7, ex + 1.7, ey + 1.7, fill=BG, outline="")

    def draw_sidebar(self):
        self.rounded(580, 130, 824, 598, 16, PANEL, "#273b35")
        for y, title, value, color in (
            (159, "当前分数", self.round.score, LIME),
            (249, "最高纪录", self.best, INK),
        ):
            self.label(603, y, title, 15, MUTED)
            self.label(600, y + 39, str(value).zfill(3), 41, color, font=MONO, bold=True)
        self.canvas.create_line(602, 224, 802, 224, fill="#30453c")
        self.canvas.create_line(602, 314, 802, 314, fill="#30453c")
        self.label(603, 344, "速度等级", 15, MUTED)
        self.label(800, 344, f"{self.round.level:02d} / 10", 14, LIME, anchor="e", font=MONO)
        for index in range(10):
            x = 603 + index * 20
            self.rounded(x, 367, x + 15, 373, 3, LIME if index < self.round.level else "#30453c")

        self.canvas.create_line(602, 395, 802, 395, fill="#30453c")
        self.label(603, 421, "操作", 15, INK, bold=True)
        for y, keys, action in (
            (453, "↑ ↓ ← → / WASD", "移动"),
            (485, "空格", "开始 / 暂停"),
            (517, "R", "重新开始"),
        ):
            self.label(603, y, keys, 13, MUTED)
            self.label(801, y, action, 13, INK, anchor="e")
        if self.state in ("playing", "paused"):
            caption = "暂停" if self.state == "playing" else "继续"
            self.button((602, 546, 802, 579), caption, self.toggle_pause, primary=False)

    def draw_overlay(self):
        titles = {
            "ready": ("准备开始", "吃到食物就会变长，每颗加 10 分。", "开始游戏"),
            "paused": ("游戏暂停", "按空格键继续。", "继续游戏"),
            "lost": ("游戏结束", f"本局得分  {self.round.score}", "再玩一局"),
            "won": ("你赢了", f"填满棋盘，获得 {self.round.score} 分。", "再玩一局"),
        }
        title, hint, button = titles[self.state]
        center = BOARD_X + BOARD_W / 2
        self.rounded(center - 155, 248, center + 155, 421, 16, "#172622", "#527057")
        self.label(center, 280, title, 28, anchor="center", bold=True)
        self.label(center, 322, hint, 14, MUTED, anchor="center")
        self.button((center - 86, 354, center + 86, 398), button, self.primary_action)

    def render(self):
        self.canvas.delete("all")
        self.buttons.clear()
        self.label(30, 65, "贪吃蛇", 47, bold=True)
        self.label(196, 74, "SNAKE", 21, LIME, font=MONO, bold=True)
        self.canvas.create_line(32, 104, 824, 104, fill="#345044")
        self.draw_board()
        self.draw_sidebar()
        self.label(32, 623, "每吃 5 颗食物升一级。碰到墙壁或身体，游戏结束。", 13, MUTED)
        if self.state != "playing":
            self.draw_overlay()


if __name__ == "__main__":
    data_dir = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    root = tk.Tk()
    SnakeApp(root, data_dir / "desktop-snake" / "best-score")
    root.mainloop()
