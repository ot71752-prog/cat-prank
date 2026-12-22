from kivy.app import App
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.graphics import Color, Rectangle, Ellipse, Line, Triangle
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.utils import get_color_from_hex
import random
import math
import time

TOTAL_FILES = 12378
STOLEN_INTERVAL = 0.35
GLITCH_INTERVAL = 5.0
GLITCH_DURATION = 0.45
SNOW_INTERVAL = 2.0
CATCH_DURATION = 3.0
CAT_SIZE = 120
SNOW_SIZE = 50
SNOW_SPEED = 320

PAYMENT_TEXT = "bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh"

RANSOM_FILES = [
    "/home/user/Documents/passport_scan.pdf",
    "/home/user/Desktop/photo_2024.jpg",
    "/home/user/Documents/diplom.docx",
    "/home/user/Pictures/family_archive.zip",
    "/home/user/Downloads/taxes_2023.xlsx",
    "/home/user/Documents/contract_final.pdf",
    "/home/user/Videos/birthday.mp4",
    "/home/user/Desktop/keys.txt",
    "/home/user/Documents/bank_statement.pdf",
    "/home/user/Pictures/wedding_raw.zip",
]
RANSOM_EXTS = [".locked", ".crypt", ".enc", ".ryk", ".dead"]


class Cat:
    def __init__(self, widget, x, y, vx, vy, size):
        self.widget = widget
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.size = size
        self.catch_until = 0.0
        self.red = False

    def update(self, dt, w, h):
        self.x += self.vx * dt
        self.y += self.vy * dt
        half = self.size / 2
        if self.x < half:
            self.x = half; self.vx = abs(self.vx)
        if self.x > w - half:
            self.x = w - half; self.vx = -abs(self.vx)
        if self.y < half:
            self.y = half; self.vy = abs(self.vy)
        if self.y > h - half:
            self.y = h - half; self.vy = -abs(self.vy)

    def hitbox(self):
        r = self.size * 0.42
        return (self.x - r, self.y - r, self.x + r, self.y + r)

    def is_catching(self, now):
        return now < self.catch_until

    def draw(self):
        canvas = self.widget.canvas.after
        r = self.size / 2
        body = get_color_from_hex("#ff3333" if self.red else "#ffcc00")
        ear = get_color_from_hex("#cc0000" if self.red else "#cc9900")
        with canvas:
            Color(*ear)
            Triangle(points=[self.x - r*0.6, self.y + r*0.4, self.x - r*0.2, self.y + r*1.0, self.x - r*0.05, self.y + r*0.5])
            Triangle(points=[self.x + r*0.6, self.y + r*0.4, self.x + r*0.2, self.y + r*1.0, self.x + r*0.05, self.y + r*0.5])
            Color(*body)
            Ellipse(pos=(self.x - r, self.y - r*0.7), size=(r*2, r*1.4))
            Color(0, 0, 0, 1)
            Ellipse(pos=(self.x - r*0.45, self.y - r*0.05), size=(r*0.3, r*0.3))
            Ellipse(pos=(self.x + r*0.15, self.y - r*0.05), size=(r*0.3, r*0.3))
            Color(1, 0, 0.4, 1)
            Ellipse(pos=(self.x - r*0.08, self.y - r*0.3), size=(r*0.16, r*0.16))


class Snowflake:
    def __init__(self, widget, x, size):
        self.widget = widget
        self.x = x
        self.y = -size / 2
        self.size = size

    def update(self, dt):
        self.y += SNOW_SPEED * dt

    def hitbox(self):
        r = self.size * 0.4
        return (self.x - r, self.y - r, self.x + r, self.y + r)

    def offscreen(self, h):
        return self.y > h + self.size

    def draw(self):
        canvas = self.widget.canvas.after
        r = self.size / 2
        with canvas:
            Color(1, 1, 1, 1)
            for i in range(6):
                ang = i * math.pi / 3
                dx = math.cos(ang) * r
                dy = math.sin(ang) * r
                Line(points=[self.x, self.y, self.x + dx, self.y + dy], width=1.5)


def rects_overlap(a, b):
    return not (a[2] < b[0] or a[0] > b[2] or a[3] < b[1] or a[1] > b[3])


class LockerWidget(FloatLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.cats = []
        self.snowflakes = []
        self.stolen = 0
        self.remaining = TOTAL_FILES
        self.percent = 0.0
        self.timer_start = time.time()
        self.cats_spawned = False
        self.glitch_active = False
        self.glitch_lines = []
        self.last_snow = time.time()

        # фон в canvas.before (не стирается при очистке canvas)
        with self.canvas.before:
            Color(0.04, 0, 0, 1)
            self.bg = Rectangle(pos=(0, 0), size=Window.size)
        self.bind(size=self._update_bg)

        # кнопка ВКЛ
        self.btn = Button(
            text="ВКЛ",
            size_hint=(0.18, 0.08),
            pos_hint={'x': 0.41, 'top': 0.55},
            background_color=(0, 0.7, 0, 1),
            font_size='20sp',
        )
        self.btn.bind(on_press=self.on_btn_press)
        self.add_widget(self.btn)

        # кнопка выхода
        self.exit_btn = Button(
            text="X",
            size_hint=(0.08, 0.06),
            pos_hint={'right': 0.98, 'top': 0.98},
            background_color=(1, 0, 0, 1),
            font_size='18sp',
        )
        self.exit_btn.bind(on_press=self.close_app)
        self.add_widget(self.exit_btn)

        # метки
        self.title_lbl = self._add_label(
            "ВАШИ ФАЙЛЫ ЗАШИФРОВАНЫ",
            {'x': 0.05, 'top': 0.93}, (0.9, 0.07),
            (1, 0.1, 0.1, 1), '20sp', True)
        self.timer_lbl = self._add_label(
            "ДО УНИЧТОЖЕНИЯ КЛЮЧА: 72:00:00",
            {'x': 0.05, 'top': 0.84}, (0.9, 0.05),
            (1, 0.8, 0, 1), '15sp', True)
        self.stolen_lbl = self._add_label(
            "Украдено: 0",
            {'x': 0.05, 'top': 0.74}, (0.42, 0.05),
            (1, 0.3, 0.3, 1), '13sp', True)
        self.remaining_lbl = self._add_label(
            f"Осталось: {TOTAL_FILES:,}".replace(",", " "),
            {'x': 0.50, 'top': 0.74}, (0.42, 0.05),
            (1, 0.8, 0, 1), '13sp', True)
        self.percent_lbl = self._add_label(
            "0.0%",
            {'x': 0.30, 'top': 0.65}, (0.40, 0.04),
            (1, 1, 1, 1), '13sp', True)

        # список файлов
        lines = [f + random.choice(RANSOM_EXTS) for f in RANSOM_FILES]
        self.files_lbl = self._add_label(
            "ЗАШИФРОВАННЫЕ ФАЙЛЫ:\n\n" + "\n".join(lines),
            {'x': 0.05, 'top': 0.54}, (0.60, 0.42),
            (1, 0.6, 0.6, 1), '10sp', False, align_left=True)

        # требование и QR
        self.req_lbl = self._add_label(
            "ТРЕБОВАНИЕ",
            {'x': 0.70, 'top': 0.54}, (0.28, 0.05),
            (1, 0.1, 0.1, 1), '16sp', True)
        self.pay_lbl = self._add_label(
            "0.05 BTC\n" + PAYMENT_TEXT,
            {'x': 0.70, 'top': 0.48}, (0.28, 0.10),
            (1, 0.8, 0.8, 1), '9sp', False)
        self.qr_lbl = self._add_label(
            "QR для оплаты",
            {'x': 0.72, 'top': 0.19}, (0.24, 0.04),
            (1, 0.2, 0.2, 1), '10sp', True)

        Clock.schedule_interval(self.update_game, 1/60)
        Clock.schedule_interval(self.steal_tick, STOLEN_INTERVAL)
        Clock.schedule_interval(self.glitch_tick, GLITCH_INTERVAL)
        Clock.schedule_interval(self.timer_tick, 0.5)

    def _add_label(self, text, pos_hint, size_hint, color, font_size, bold=False, align_left=False):
        lbl = Label(
            text=text, pos_hint=pos_hint, size_hint=size_hint,
            color=color, font_size=font_size, bold=bold,
            halign='left' if align_left else 'center',
            valign='middle',
        )
        lbl.bind(size=lambda inst, val: setattr(inst, 'text_size', (val[0], val[1])))
        self.add_widget(lbl)
        return lbl

    def _update_bg(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size

    def on_touch_move(self, touch):
        if self.btn and not self.btn.disabled:
            bx, by = self.btn.pos
            bw, bh = self.btn.size
            cx, cy = bx + bw/2, by + bh/2
            dist = math.hypot(cx - touch.x, cy - touch.y)
            if dist < 160:
                dx, dy = cx - touch.x, cy - touch.y
                d = dist or 1
                nx = bx + (dx/d) * 45
                ny = by + (dy/d) * 45
                nx = max(0, min(self.width - bw, nx))
                ny = max(0, min(self.height - bh, ny))
                self.btn.pos = (nx, ny)
        return super().on_touch_move(touch)

    def on_touch_down(self, touch):
        if self.btn and not self.btn.disabled:
            bx, by = self.btn.pos
            bw, bh = self.btn.size
            if bx <= touch.x <= bx + bw and by <= touch.y <= by + bh:
                # убегает при нажатии
                self.btn.pos = (
                    max(0, min(self.width - bw, bx + random.choice([-80, 80]))),
                    max(0, min(self.height - bh, by + random.choice([-80, 80]))),
                )
                return True
        return super().on_touch_down(touch)

    def on_btn_press(self, instance):
        if not self.cats_spawned:
            self.cats_spawned = True
            self.btn.opacity = 0
            self.btn.disabled = True
            self.spawn_cats()

    def close_app(self, instance):
        App.get_running_app().stop()

    def spawn_cats(self):
        w, h = self.width, self.height
        for _ in range(6):
            x = random.uniform(CAT_SIZE, max(CAT_SIZE+1, w - CAT_SIZE))
            y = random.uniform(CAT_SIZE, max(CAT_SIZE+1, h - CAT_SIZE))
            vx = random.choice([-1, 1]) * random.uniform(80, 180)
            vy = random.choice([-1, 1]) * random.uniform(80, 180)
            self.cats.append(Cat(self, x, y, vx, vy, CAT_SIZE))

    def steal_tick(self, dt):
        if self.stolen < TOTAL_FILES:
            self.stolen = min(TOTAL_FILES, self.stolen + random.randint(1, 7))
            self.remaining = max(0, TOTAL_FILES - self.stolen)
            self.percent = (self.stolen / TOTAL_FILES) * 100
            self.stolen_lbl.text = f"Украдено: {self.stolen:,}".replace(",", " ")
            self.remaining_lbl.text = f"Осталось: {self.remaining:,}".replace(",", " ")
            self.percent_lbl.text = f"{self.percent:.1f}%"

    def timer_tick(self, dt):
        elapsed = int(time.time() - self.timer_start)
        total = max(0, 72 * 3600 - elapsed)
        h, m, s = total // 3600, (total % 3600) // 60, total % 60
        self.timer_lbl.text = f"ДО УНИЧТОЖЕНИЯ КЛЮЧА: {h:02d}:{m:02d}:{s:02d}"

    def glitch_tick(self, dt):
        if self.glitch_active:
            return
        self.glitch_active = True
        self.glitch_lines = []
        w, h = self.width, self.height
        for _ in range(12):
            y = random.uniform(0, h)
            lh = random.uniform(2, 8)
            col = random.choice([(1,0,0.2,1), (0,1,1,1), (1,0,1,1), (0,1,0.4,1)])
            self.glitch_lines.append((y, lh, col))
        Clock.schedule_once(self.glitch_off, GLITCH_DURATION)

    def glitch_off(self, dt):
        self.glitch_active = False
        self.glitch_lines = []

    def _draw_qr(self, canvas, x, y, size):
        with canvas:
            Color(1, 1, 1, 1)
            Rectangle(pos=(x, y), size=(size, size))
            Color(1, 0, 0, 1)
            Line(rectangle=(x, y, size, size), width=2)
            n = 13
            cell = (size - 12) / n
            ox = x + 6
            oy = y + 6
            rng = random.Random(42)
            for i in range(n):
                for j in range(n):
                    in_marker = (i < 4 and j < 4) or (i < 4 and j >= n - 4) or (i >= n - 4 and j < 4)
                    if in_marker:
                        if i in (0,3) or j in (0,3):
                            fill = True
                        elif 1 <= i <= 2 and 1 <= j <= 2:
                            fill = True
                        else:
                            fill = False
                    else:
                        fill = rng.random() < 0.45
                    if fill:
                        Color(0, 0, 0, 1)
                        Rectangle(pos=(ox + i*cell, oy + j*cell), size=(cell, cell))

    def update_game(self, dt):
        now = time.time()
        w, h = self.width, self.height
        if w < 10 or h < 10:
            return

        for cat in self.cats:
            cat.update(dt, w, h)

        if now - self.last_snow >= SNOW_INTERVAL:
            self.snowflakes.append(Snowflake(self, random.uniform(SNOW_SIZE, max(SNOW_SIZE+1, w - SNOW_SIZE)), SNOW_SIZE))
            self.last_snow = now

        for snow in self.snowflakes[:]:
            snow.update(dt)
            for cat in self.cats:
                if not cat.is_catching(now) and rects_overlap(cat.hitbox(), snow.hitbox()):
                    cat.catch_until = now + CATCH_DURATION
                    cat.red = True
                    self.snowflakes.remove(snow)
                    break
            else:
                if snow.offscreen(h):
                    self.snowflakes.remove(snow)

        for cat in self.cats:
            if cat.red and not cat.is_catching(now):
                cat.red = False

        # Очищаем canvas и canvas.after, рисуем заново
        self.canvas.clear()
        self.canvas.after.clear()

        with self.canvas:
            # рамка
            Color(1, 0, 0, 1)
            Line(rectangle=(5, 5, w - 10, h - 10), width=3)

            # прогресс-бар
            pb_x = w * 0.05
            pb_y = h * 0.55
            pb_w = w * 0.60
            pb_h = h * 0.03
            Color(0, 0.25, 0, 1)
            Rectangle(pos=(pb_x, pb_y), size=(pb_w, pb_h))
            Color(0, 1, 0.4, 1)
            Rectangle(pos=(pb_x, pb_y), size=(pb_w * self.percent / 100.0, pb_h))
            Color(1, 0, 0, 1)
            Line(rectangle=(pb_x, pb_y, pb_w, pb_h), width=1.5)

            # QR код
            qr_size = min(w * 0.22, h * 0.22)
            self._draw_qr(self.canvas, w * 0.74, h * 0.20, qr_size)

        # коты, снежинки и глитч поверх всего
        for cat in self.cats:
            cat.draw()
        for snow in self.snowflakes:
            snow.draw()

        with self.canvas.after:
            if self.glitch_active:
                for y, lh, col in self.glitch_lines:
                    Color(*col)
                    Rectangle(pos=(0, y), size=(w, lh))


class FunLockerApp(App):
    def build(self):
        Window.clearcolor = (0.04, 0, 0, 1)
        Window.fullscreen = 'auto'
        return LockerWidget()


if __name__ == "__main__":
    FunLockerApp().run()
