import tkinter as tk
from tkinter import filedialog, messagebox
import math

# Строгое требование из дополнений: precision epsilon = 10^-7
EPS = 1e-7


def eq(a, b):
    return abs(a - b) <= EPS


def lt(a, b):
    return a < b - EPS


def le(a, b):
    return a <= b + EPS


def gt(a, b):
    return a > b + EPS


def ge(a, b):
    return a >= b - EPS


class ClippingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Лабораторная работа №5 — Лианг-Барски и Отсечение многоугольников")
        self.root.geometry("1150x750")

        # Параметры камеры (система координат и зум)
        self.scale = 45.0  # пикселей на 1 единицу координат
        self.offset_x = 450.0
        self.offset_y = 375.0

        # Данные сцены
        self.segments = []  # Список кортежей (x1, y1, x2, y2)
        self.window = [-2.0, -2.0, 4.0, 3.0]  # [xmin, ymin, xmax, ymax]
        # Выпуклый многоугольник для второй части (можно менять или двигать окно)
        self.polygon = [
            (-3.5, 0.5),
            (-1.0, 4.2),
            (3.0, 4.0),
            (5.2, 1.0),
            (2.5, -3.2),
            (-2.0, -2.8)
        ]

        # Режим отображения: "segments" или "polygon"
        self.mode = tk.StringVar(value="both")

        # Состояние мыши для перетаскивания
        self.drag_mode = None  # "pan" или "window"
        self.last_mouse = (0, 0)

        self._setup_ui()
        self.load_default_or_file("input.txt")
        self.redraw()

    def _setup_ui(self):
        # Панель управления справа
        control_frame = tk.Frame(self.root, width=300, padx=12, pady=12, bg="#f0f0f0")
        control_frame.pack(side=tk.RIGHT, fill=tk.Y)
        control_frame.pack_propagate(False)

        tk.Label(control_frame, text="Управление и режимы", font=("Arial", 12, "bold"), bg="#f0f0f0").pack(anchor="w", pady=(0, 8))

        tk.Button(control_frame, text="Загрузить файл (*.txt)", command=self.open_file_dialog, bg="#e1e8f0").pack(fill=tk.X, pady=3)
        tk.Button(control_frame, text="Добавить вырожденные тесты", command=self.add_corner_cases, bg="#e1e8f0").pack(fill=tk.X, pady=3)
        tk.Button(control_frame, text="Сбросить камеру", command=self.reset_camera).pack(fill=tk.X, pady=3)

        tk.Label(control_frame, text="Что отображать:", font=("Arial", 10, "bold"), bg="#f0f0f0").pack(anchor="w", pady=(12, 4))
        tk.Radiobutton(control_frame, text="Отрезки + Многоугольник", variable=self.mode, value="both", command=self.redraw, bg="#f0f0f0").pack(anchor="w")
        tk.Radiobutton(control_frame, text="Только Лианг-Барски (отрезки)", variable=self.mode, value="segments", command=self.redraw, bg="#f0f0f0").pack(anchor="w")
        tk.Radiobutton(control_frame, text="Только выпуклый многоугольник", variable=self.mode, value="polygon", command=self.redraw, bg="#f0f0f0").pack(anchor="w")

        # Инструкция по интерактивности
        help_text = (
            "Интерактив (мышкой):\n"
            "• ЛКМ внутри окна: двигать окно\n"
            "• ЛКМ снаружи окна: двигать сетку\n"
            "• Колесо мыши: масштаб (Zoom)"
        )
        tk.Label(control_frame, text=help_text, justify=tk.LEFT, font=("Arial", 9), fg="#333", bg="#e8e8e8", padx=8, pady=8).pack(fill=tk.X, pady=12)

        # Статистика и метрики
        tk.Label(control_frame, text="Статистика и Robustness:", font=("Arial", 10, "bold"), bg="#f0f0f0").pack(anchor="w")
        self.stats_label = tk.Label(control_frame, text="", justify=tk.LEFT, font=("Consolas", 9), bg="#ffffff", relief=tk.SUNKEN, anchor="nw", padx=6, pady=6)
        self.stats_label.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

        # Холст
        self.canvas = tk.Canvas(self.root, bg="white", highlightthickness=0)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Бинды мыши
        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.canvas.bind("<MouseWheel>", self.on_mouse_wheel)  # Windows / macOS
        self.canvas.bind("<Button-4>", self.on_mouse_wheel)    # Linux scroll up
        self.canvas.bind("<Button-5>", self.on_mouse_wheel)    # Linux scroll down
        self.canvas.bind("<Configure>", lambda e: self.redraw())

    # --- Преобразование координат ---
    def world_to_screen(self, wx, wy):
        sx = self.offset_x + wx * self.scale
        sy = self.offset_y - wy * self.scale
        return sx, sy

    def screen_to_world(self, sx, sy):
        wx = (sx - self.offset_x) / self.scale
        wy = (self.offset_y - sy) / self.scale
        return wx, wy

    # --- Работа с файлами ---
    def load_default_or_file(self, filepath):
        try:
            self.parse_file(filepath)
        except Exception:
            # Если файл не найден, загружаем встроенный набор
            self.segments = [
                (-4.0, -2.0, 6.0, 5.0),
                (1.0, 1.0, 3.0, 3.0),
                (-3.0, 2.0, -3.0, 4.0),
                (-2.0, 3.0, 4.0, 3.0),   # На верхней границе окна
                (-2.0, -2.0, -2.0, -2.0)  # Вырожденная точка в углу
            ]

    def open_file_dialog(self):
        path = filedialog.askopenfilename(filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if path:
            try:
                self.parse_file(path)
                self.redraw()
            except Exception as e:
                messagebox.showerror("Ошибка чтения файла", str(e))

    def parse_file(self, filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]
        n = int(lines[0])
        segs = []
        for i in range(1, n + 1):
            x1, y1, x2, y2 = map(float, lines[i].split())
            segs.append((x1, y1, x2, y2))
        xmin, ymin, xmax, ymax = map(float, lines[n + 1].split())
        if xmin > xmax:
            xmin, xmax = xmax, xmin
        if ymin > ymax:
            ymin, ymax = ymax, ymin
        self.segments = segs
        self.window = [xmin, ymin, xmax, ymax]

    def add_corner_cases(self):
        xmin, ymin, xmax, ymax = self.window
        # Добавляем граничные случаи из требований:
        # 1. Отрезок точно на границе
        # 2. Точка (нулевой отрезок) ровно в вершине окна
        # 3. Отрезок, проходящий строго через две вершины окна
        self.segments.extend([
            (xmin, ymin, xmax, ymin),       # На нижней границе
            (xmax, ymax, xmax, ymax),       # Точка в правой верхней вершине
            (xmin - 1, ymin - 1, xmax + 1, ymax + 1),  # Диагональ через вершины
            (xmin - 2, (ymin + ymax) / 2, xmin, (ymin + ymax) / 2)  # Касается левой границы
        ])
        self.redraw()

    def reset_camera(self):
        self.scale = 45.0
        self.offset_x = self.canvas.winfo_width() / 2 or 450.0
        self.offset_y = self.canvas.winfo_height() / 2 or 375.0
        self.redraw()

    # =========================================================================
    # ЧАСТЬ 1: АЛГОРИТМ ЛИАНГА-БАРСКИ (Параметрический + AABB + eps-устойчивость)
    # =========================================================================
    def liang_barsky(self, x1, y1, x2, y2, xmin, ymin, xmax, ymax):
        """
        Возвращает: (видим_ли, (nx1, ny1, nx2, ny2), число_умножений_и_делений)
        """
        ops = 0

        # 1. Быстрая отбраковка по AABB (Axis-Aligned Bounding Box)
        if max(x1, x2) < xmin - EPS or min(x1, x2) > xmax + EPS or \
           max(y1, y2) < ymin - EPS or min(y1, y2) > ymax + EPS:
            return False, None, ops

        dx = x2 - x1
        dy = y2 - y1

        # Вырожденный случай: отрезок нулевой длины (точка)
        if eq(dx, 0.0) and eq(dy, 0.0):
            if ge(x1, xmin) and le(x1, xmax) and ge(y1, ymin) and le(y1, ymax):
                return True, (x1, y1, x2, y2), ops
            return False, None, ops

        p = [-dx, dx, -dy, dy]
        q = [x1 - xmin, xmax - x1, y1 - ymin, ymax - y1]

        t0 = 0.0
        t1 = 1.0

        for i in range(4):
            if eq(p[i], 0.0):
                # Отрезок параллелен i-й границе окна
                if lt(q[i], 0.0):
                    # Строго снаружи границы -> невидим
                    return False, None, ops
            else:
                r = q[i] / p[i]
                ops += 1  # Одно деление
                if p[i] < 0.0:
                    # Вход в полуплоскость окна
                    if gt(r, t1):
                        return False, None, ops
                    if gt(r, t0):
                        t0 = r
                else:
                    # Выход из полуплоскости окна
                    if lt(r, t0):
                        return False, None, ops
                    if lt(r, t1):
                        t1 = r

        if gt(t0, t1):
            return False, None, ops

        nx1 = x1 + t0 * dx
        ny1 = y1 + t0 * dy
        nx2 = x1 + t1 * dx
        ny2 = y1 + t1 * dy
        ops += 4  # Четыре умножения для вычисления новых координат

        return True, (nx1, ny1, nx2, ny2), ops

    # =========================================================================
    # ЧАСТЬ 2: АЛГОРИТМ ОТСЕЧЕНИЯ ВЫПУКЛОГО МНОГОУГОЛЬНИКА (Сазерленд-Ходжман)
    # =========================================================================
    def clip_convex_polygon(self, poly, xmin, ymin, xmax, ymax):
        """
        Отсечение выпуклого (и даже произвольного) многоугольника по 4 ребрам окна.
        Использует eps-сравнения для исключения дублирования вершин при прохождении через углы.
        """
        if not poly:
            return []

        # 4 отсекающие границы: (имя, функция_проверки_внутри, функция_пересечения)
        edges = [
            ("LEFT",   lambda p: ge(p[0], xmin), lambda p1, p2: (xmin, p1[1] + (p2[1] - p1[1]) * (xmin - p1[0]) / (p2[0] - p1[0]))),
            ("RIGHT",  lambda p: le(p[0], xmax), lambda p1, p2: (xmax, p1[1] + (p2[1] - p1[1]) * (xmax - p1[0]) / (p2[0] - p1[0]))),
            ("BOTTOM", lambda p: ge(p[1], ymin), lambda p1, p2: (p1[0] + (p2[0] - p1[0]) * (ymin - p1[1]) / (p2[1] - p1[1]), ymin)),
            ("TOP",    lambda p: le(p[1], ymax), lambda p1, p2: (p1[0] + (p2[0] - p1[0]) * (ymax - p1[1]) / (p2[1] - p1[1]), ymax)),
        ]

        output = list(poly)

        for _, is_inside, intersect in edges:
            if not output:
                break
            input_list = output
            output = []
            s = input_list[-1]

            for e in input_list:
                e_in = is_inside(e)
                s_in = is_inside(s)

                if e_in:
                    if not s_in:
                        pt = intersect(s, e)
                        if not output or not (eq(output[-1][0], pt[0]) and eq(output[-1][1], pt[1])):
                            output.append(pt)
                    if not output or not (eq(output[-1][0], e[0]) and eq(output[-1][1], e[1])):
                        output.append(e)
                elif s_in:
                    pt = intersect(s, e)
                    if not output or not (eq(output[-1][0], pt[0]) and eq(output[-1][1], pt[1])):
                        output.append(pt)
                s = e

        # Удаляем замыкающий дубликат, если первая и последняя вершины совпали с точностью EPS
        if len(output) > 1 and eq(output[0][0], output[-1][0]) and eq(output[0][1], output[-1][1]):
            output.pop()

        return output

    # --- Обработка мыши ---
    def on_mouse_down(self, event):
        wx, wy = self.screen_to_world(event.x, event.y)
        xmin, ymin, xmax, ymax = self.window
        self.last_mouse = (event.x, event.y)

        # Проверяем, кликнул ли пользователь внутрь отсекающего окна
        if xmin <= wx <= xmax and ymin <= wy <= ymax:
            self.drag_mode = "window"
        else:
            self.drag_mode = "pan"

    def on_mouse_drag(self, event):
        dx_px = event.x - self.last_mouse[0]
        dy_px = event.y - self.last_mouse[1]
        self.last_mouse = (event.x, event.y)

        if self.drag_mode == "pan":
            self.offset_x += dx_px
            self.offset_y += dy_px
        elif self.drag_mode == "window":
            dx_w = dx_px / self.scale
            dy_w = -dy_px / self.scale
            self.window[0] += dx_w
            self.window[1] += dy_w
            self.window[2] += dx_w
            self.window[3] += dy_w

        self.redraw()

    def on_mouse_up(self, event):
        self.drag_mode = None

    def on_mouse_wheel(self, event):
        # Определяем направление прокрутки
        if event.num == 4 or event.delta > 0:
            factor = 1.15
        else:
            factor = 1 / 1.15

        wx, wy = self.screen_to_world(event.x, event.y)
        self.scale = max(5.0, min(500.0, self.scale * factor))
        # Зум относительно курсора мыши
        self.offset_x = event.x - wx * self.scale
        self.offset_y = event.y + wy * self.scale
        self.redraw()

    # --- Отрисовка ---
    def draw_grid(self):
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()

        # Выбираем адаптивный шаг сетки
        step = 1.0
        while step * self.scale < 35:
            step *= 2
        while step * self.scale > 100:
            step /= 2

        wx_min, wy_max = self.screen_to_world(0, 0)
        wx_max, wy_min = self.screen_to_world(w, h)

        start_x = math.floor(wx_min / step) * step
        x = start_x
        while x <= wx_max:
            sx, _ = self.world_to_screen(x, 0)
            color = "#888888" if eq(x, 0) else "#eeeeee"
            width = 2 if eq(x, 0) else 1
            self.canvas.create_line(sx, 0, sx, h, fill=color, width=width)
            if not eq(x, 0):
                _, sy0 = self.world_to_screen(0, 0)
                sy_label = min(max(sy0 + 12, 12), h - 12)
                self.canvas.create_text(sx, sy_label, text=f"{x:g}", fill="#666", font=("Arial", 8))
            x += step

        start_y = math.floor(wy_min / step) * step
        y = start_y
        while y <= wy_max:
            _, sy = self.world_to_screen(0, y)
            color = "#888888" if eq(y, 0) else "#eeeeee"
            width = 2 if eq(y, 0) else 1
            self.canvas.create_line(0, sy, w, sy, fill=color, width=width)
            if not eq(y, 0):
                sx0, _ = self.world_to_screen(0, 0)
                sx_label = min(max(sx0 - 15, 18), w - 18)
                self.canvas.create_text(sx_label, sy, text=f"{y:g}", fill="#666", font=("Arial", 8))
            y += step

    def redraw(self):
        self.canvas.delete("all")
        self.draw_grid()

        xmin, ymin, xmax, ymax = self.window
        mode = self.mode.get()

        total_ops = 0
        visible_segs = 0

        # 1. Отрисовка многоугольника (если включено)
        clipped_poly = []
        if mode in ("both", "polygon"):
            # Исходный многоугольник (пунктирный синий/фиолетовый)
            orig_pts = [coord for pt in self.polygon for coord in self.world_to_screen(*pt)]
            if len(orig_pts) >= 6:
                self.canvas.create_polygon(orig_pts, outline="#8a2be2", fill="", width=2, dash=(5, 3))

            # Отсеченный многоугольник
            clipped_poly = self.clip_convex_polygon(self.polygon, xmin, ymin, xmax, ymax)
            if len(clipped_poly) >= 3:
                clip_pts = [coord for pt in clipped_poly for coord in self.world_to_screen(*pt)]
                self.canvas.create_polygon(clip_pts, outline="#008000", fill="#a8e6cf", stipple="gray50", width=3)
                for px, py in clipped_poly:
                    sx, sy = self.world_to_screen(px, py)
                    self.canvas.create_oval(sx - 4, sy - 4, sx + 4, sy + 4, fill="#006400", outline="white")

        # 2. Отрисовка отсекающего окна (синий прямоугольник)
        sx1, sy1 = self.world_to_screen(xmin, ymax)
        sx2, sy2 = self.world_to_screen(xmax, ymin)
        self.canvas.create_rectangle(sx1, sy1, sx2, sy2, outline="#0055ff", width=2.5)
        self.canvas.create_text(sx1 + 5, sy1 - 10, text="Отсекающее окно", anchor="w", fill="#0055ff", font=("Arial", 9, "bold"))

        # 3. Отрисовка отрезков и алгоритм Лианга-Барски
        if mode in ("both", "segments"):
            for x1, y1, x2, y2 in self.segments:
                # Исходный отрезок (серый/красноватый тонкий)
                ix1, iy1 = self.world_to_screen(x1, y1)
                ix2, iy2 = self.world_to_screen(x2, y2)

                if eq(x1, x2) and eq(y1, y2):
                    # Вырожденная точка
                    self.canvas.create_oval(ix1 - 3, iy1 - 3, ix1 + 3, iy1 + 3, outline="#cc3333", width=1.5)
                else:
                    self.canvas.create_line(ix1, iy1, ix2, iy2, fill="#ff9999", width=1.5, dash=(4, 2))

                # Отсечение Лианга-Барски
                vis, clipped, ops = self.liang_barsky(x1, y1, x2, y2, xmin, ymin, xmax, ymax)
                total_ops += ops
                if vis:
                    visible_segs += 1
                    cx1, cy1, cx2, cy2 = clipped
                    scx1, scy1 = self.world_to_screen(cx1, cy1)
                    scx2, scy2 = self.world_to_screen(cx2, cy2)

                    if eq(cx1, cx2) and eq(cy1, cy2):
                        # Видимая точка (например, ровно в вершине окна)
                        self.canvas.create_oval(scx1 - 5, scy1 - 5, scx1 + 5, scy1 + 5, fill="#00aa00", outline="black")
                    else:
                        self.canvas.create_line(scx1, scy1, scx2, scy2, fill="#00aa00", width=3)
                        self.canvas.create_oval(scx1 - 3, scy1 - 3, scx1 + 3, scy1 + 3, fill="#006600", outline="")
                        self.canvas.create_oval(scx2 - 3, scy2 - 3, scx2 + 3, scy2 + 3, fill="#006600", outline="")

        # Обновление статистики
        stats = (
            f"EPS = {EPS}\n"
            f"Окно: [{xmin:.2f}, {ymin:.2f}] -\n"
            f"      [{xmax:.2f}, {ymax:.2f}]\n"
            f"-----------------------------\n"
            f"Отрезков всего: {len(self.segments)}\n"
            f"Видимых отрезков: {visible_segs}\n"
            f"Операций (* и /): {total_ops}\n"
            f"-----------------------------\n"
            f"Вершин многоуг.: {len(self.polygon)}\n"
            f"После отсечения: {len(clipped_poly)}"
        )
        self.stats_label.config(text=stats)


if __name__ == "__main__":
    root = tk.Tk()
    app = ClippingApp(root)
    root.mainloop()