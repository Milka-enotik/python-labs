import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import math
import random
import time
import threading

# ==================== Виртуальный растр ====================
class VirtualGrid:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.offset_x = width // 2
        self.offset_y = height // 2
        self.data = [[0.0 for _ in range(width)] for _ in range(height)]

    def clear(self):
        for row in self.data:
            for i in range(len(row)):
                row[i] = 0.0

    def set_pixel(self, x, y, intensity=1.0):
        gx = x + self.offset_x
        gy = y + self.offset_y
        if 0 <= gx < self.width and 0 <= gy < self.height:
            self.data[gy][gx] = max(self.data[gy][gx], intensity)

    def get_pixel(self, x, y):
        gx = x + self.offset_x
        gy = y + self.offset_y
        if 0 <= gx < self.width and 0 <= gy < self.height:
            return self.data[gy][gx]
        return 0.0

# ==================== Алгоритмы растеризации ====================
class RasterEngine:
    @staticmethod
    def step_line(grid, x0, y0, x1, y1):
        """Пошаговый алгоритм (простой)"""
        dx = x1 - x0
        dy = y1 - y0
        if abs(dx) >= abs(dy):
            if x0 > x1:
                x0, x1 = x1, x0
                y0, y1 = y1, y0
                dx = -dx
                dy = -dy
            for x in range(x0, x1 + 1):
                y = y0 + (x - x0) * dy / dx if dx != 0 else y0
                grid.set_pixel(x, round(y), 1.0)
        else:
            if y0 > y1:
                x0, x1 = x1, x0
                y0, y1 = y1, y0
                dx = -dx
                dy = -dy
            for y in range(y0, y1 + 1):
                x = x0 + (y - y0) * dx / dy if dy != 0 else x0
                grid.set_pixel(round(x), y, 1.0)

    @staticmethod
    def dda_line(grid, x0, y0, x1, y1):
        """Цифровой дифференциальный анализатор"""
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy))
        if steps == 0:
            grid.set_pixel(x0, y0, 1.0)
            return
        x_inc = dx / steps
        y_inc = dy / steps
        x = x0
        y = y0
        for i in range(steps + 1):
            grid.set_pixel(round(x), round(y), 1.0)
            x += x_inc
            y += y_inc

    @staticmethod
    def bresenham_line(grid, x0, y0, x1, y1):
        """Алгоритм Брезенхема для линии (все 8 октантов)"""
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            grid.set_pixel(x0, y0, 1.0)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    @staticmethod
    def bresenham_circle(grid, xc, yc, r):
        """Алгоритм Брезенхема для окружности (все 8 октантов)"""
        x = 0
        y = r
        d = 3 - 2 * r
        while y >= x:
            grid.set_pixel(xc + x, yc + y, 1.0)
            grid.set_pixel(xc - x, yc + y, 1.0)
            grid.set_pixel(xc + x, yc - y, 1.0)
            grid.set_pixel(xc - x, yc - y, 1.0)
            grid.set_pixel(xc + y, yc + x, 1.0)
            grid.set_pixel(xc - y, yc + x, 1.0)
            grid.set_pixel(xc + y, yc - x, 1.0)
            grid.set_pixel(xc - y, yc - x, 1.0)
            if d < 0:
                d = d + 4 * x + 6
            else:
                d = d + 4 * (x - y) + 10
                y -= 1
            x += 1

    @staticmethod
    def wu_line(grid, x0, y0, x1, y1):
        """Алгоритм Ву (сглаживание линий)"""
        def plot(x, y, c):
            grid.set_pixel(x, y, c)
        steep = abs(y1 - y0) > abs(x1 - x0)
        if steep:
            x0, y0 = y0, x0
            x1, y1 = y1, x1
        if x0 > x1:
            x0, x1 = x1, x0
            y0, y1 = y1, y0
        dx = x1 - x0
        dy = y1 - y0
        gradient = dy / dx if dx != 0 else 1.0
        # первый конец
        xend = math.floor(x0 + 0.5)
        yend = y0 + gradient * (xend - x0)
        xgap = 1 - abs(xend - x0)
        xpxl1 = xend
        ypxl1 = math.floor(yend)
        if steep:
            plot(ypxl1, xpxl1, (1 - (yend - ypxl1)) * xgap)
            plot(ypxl1 + 1, xpxl1, (yend - ypxl1) * xgap)
        else:
            plot(xpxl1, ypxl1, (1 - (yend - ypxl1)) * xgap)
            plot(xpxl1, ypxl1 + 1, (yend - ypxl1) * xgap)
        intery = yend + gradient
        # второй конец
        xend = math.floor(x1 + 0.5)
        yend = y1 + gradient * (xend - x1)
        xgap = 1 - abs(xend - x1)
        xpxl2 = xend
        ypxl2 = math.floor(yend)
        if steep:
            plot(ypxl2, xpxl2, (1 - (yend - ypxl2)) * xgap)
            plot(ypxl2 + 1, xpxl2, (yend - ypxl2) * xgap)
        else:
            plot(xpxl2, ypxl2, (1 - (yend - ypxl2)) * xgap)
            plot(xpxl2, ypxl2 + 1, (yend - ypxl2) * xgap)
        # основной цикл
        if steep:
            for x in range(xpxl1 + 1, xpxl2):
                y = math.floor(intery)
                plot(y, x, 1 - (intery - y))
                plot(y + 1, x, intery - y)
                intery += gradient
        else:
            for x in range(xpxl1 + 1, xpxl2):
                y = math.floor(intery)
                plot(x, y, 1 - (intery - y))
                plot(x, y + 1, intery - y)
                intery += gradient

    @staticmethod
    def castle_piteway_circle(grid, xc, yc, r):
        """Упрощённый целочисленный алгоритм Кастла-Питвея для окружности"""
        x = 0
        y = r
        d = 1 - r
        while x <= y:
            grid.set_pixel(xc + x, yc + y, 1.0)
            grid.set_pixel(xc - x, yc + y, 1.0)
            grid.set_pixel(xc + x, yc - y, 1.0)
            grid.set_pixel(xc - x, yc - y, 1.0)
            grid.set_pixel(xc + y, yc + x, 1.0)
            grid.set_pixel(xc - y, yc + x, 1.0)
            grid.set_pixel(xc + y, yc - x, 1.0)
            grid.set_pixel(xc - y, yc - x, 1.0)
            if d < 0:
                d += 2 * x + 3
            else:
                d += 2 * (x - y) + 5
                y -= 1
            x += 1

# ==================== Отрисовка сетки ====================
class GridPainter:
    def __init__(self, canvas, grid, zoom=10):
        self.canvas = canvas
        self.grid = grid
        self.zoom = zoom
        self.show_grid = True
        self.show_axes = True

    def draw(self):
        self.canvas.delete("all")
        w = self.grid.width * self.zoom
        h = self.grid.height * self.zoom
        # сетка
        if self.show_grid:
            for x in range(self.grid.width + 1):
                x_screen = x * self.zoom
                self.canvas.create_line(x_screen, 0, x_screen, h, fill="#e0e0e0")
            for y in range(self.grid.height + 1):
                y_screen = y * self.zoom
                self.canvas.create_line(0, y_screen, w, y_screen, fill="#e0e0e0")
        # оси
        if self.show_axes:
            gy = self.grid.offset_y
            y_screen = gy * self.zoom
            self.canvas.create_line(0, y_screen, w, y_screen, fill="black", width=2)
            gx = self.grid.offset_x
            x_screen = gx * self.zoom
            self.canvas.create_line(x_screen, 0, x_screen, h, fill="black", width=2)
            self.canvas.create_text(w - 10, y_screen - 10, text="X", anchor="se", font=("Arial", 10, "bold"))
            self.canvas.create_text(x_screen + 10, 10, text="Y", anchor="nw", font=("Arial", 10, "bold"))
            for val in [-50, 0, 50]:
                gx_val = val + self.grid.offset_x
                if 0 <= gx_val < self.grid.width:
                    x_screen = gx_val * self.zoom + self.zoom // 2
                    self.canvas.create_text(x_screen, y_screen + 15, text=str(val), anchor="n")
            for val in [-50, 0, 50]:
                gy_val = val + self.grid.offset_y
                if 0 <= gy_val < self.grid.height:
                    y_screen = gy_val * self.zoom + self.zoom // 2
                    self.canvas.create_text(x_screen - 15, y_screen, text=str(val), anchor="e")
        # пиксели
        for gy in range(self.grid.height):
            for gx in range(self.grid.width):
                intensity = self.grid.data[gy][gx]
                if intensity > 0:
                    x_screen = gx * self.zoom
                    y_screen = gy * self.zoom
                    c = int(255 * (1 - intensity))
                    color = f"#{c:02x}{c:02x}{c:02x}"
                    self.canvas.create_rectangle(x_screen, y_screen,
                                                 x_screen + self.zoom, y_screen + self.zoom,
                                                 fill=color, outline="")
        self.canvas.config(scrollregion=(0, 0, w, h))

# ==================== Главное приложение ====================
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Лабораторная работа 4: Базовые растровые алгоритмы")
        self.geometry("1100x700")

        self.grid_size = 100
        self.virtual_grid = VirtualGrid(self.grid_size, self.grid_size)

        # Левая панель
        left_frame = tk.Frame(self, width=300, padx=10, pady=10)
        left_frame.pack(side=tk.LEFT, fill=tk.Y)

        tk.Label(left_frame, text="Алгоритм:", font=("Arial", 12, "bold")).pack(anchor="w")
        self.algo_var = tk.StringVar(value="Брезенхем (линия)")
        algos = ["Пошаговый (линия)", "ЦДА (линия)", "Брезенхем (линия)",
                 "Брезенхем (окружность)", "Ву (сглаживание)", "Кастл-Питвей (окружность)"]
        self.algo_combo = ttk.Combobox(left_frame, textvariable=self.algo_var, values=algos, state="readonly")
        self.algo_combo.pack(fill=tk.X, pady=5)

        # Поля для линии
        self.line_frame = tk.LabelFrame(left_frame, text="Линия", padx=5, pady=5)
        self.line_frame.pack(fill=tk.X, pady=5)
        tk.Label(self.line_frame, text="x0:").grid(row=0, column=0, sticky="e")
        self.x0_entry = tk.Entry(self.line_frame, width=8)
        self.x0_entry.grid(row=0, column=1, padx=2, pady=2)
        self.x0_entry.insert(0, "-20")
        tk.Label(self.line_frame, text="y0:").grid(row=0, column=2, sticky="e")
        self.y0_entry = tk.Entry(self.line_frame, width=8)
        self.y0_entry.grid(row=0, column=3, padx=2, pady=2)
        self.y0_entry.insert(0, "-10")
        tk.Label(self.line_frame, text="x1:").grid(row=1, column=0, sticky="e")
        self.x1_entry = tk.Entry(self.line_frame, width=8)
        self.x1_entry.grid(row=1, column=1, padx=2, pady=2)
        self.x1_entry.insert(0, "20")
        tk.Label(self.line_frame, text="y1:").grid(row=1, column=2, sticky="e")
        self.y1_entry = tk.Entry(self.line_frame, width=8)
        self.y1_entry.grid(row=1, column=3, padx=2, pady=2)
        self.y1_entry.insert(0, "10")

        # Поля для окружности
        self.circle_frame = tk.LabelFrame(left_frame, text="Окружность", padx=5, pady=5)
        self.circle_frame.pack(fill=tk.X, pady=5)
        tk.Label(self.circle_frame, text="xc:").grid(row=0, column=0, sticky="e")
        self.xc_entry = tk.Entry(self.circle_frame, width=8)
        self.xc_entry.grid(row=0, column=1, padx=2, pady=2)
        self.xc_entry.insert(0, "0")
        tk.Label(self.circle_frame, text="yc:").grid(row=0, column=2, sticky="e")
        self.yc_entry = tk.Entry(self.circle_frame, width=8)
        self.yc_entry.grid(row=0, column=3, padx=2, pady=2)
        self.yc_entry.insert(0, "0")
        tk.Label(self.circle_frame, text="r:").grid(row=1, column=0, sticky="e")
        self.r_entry = tk.Entry(self.circle_frame, width=8)
        self.r_entry.grid(row=1, column=1, padx=2, pady=2)
        self.r_entry.insert(0, "30")

        # Кнопки
        btn_frame = tk.Frame(left_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        tk.Button(btn_frame, text="Нарисовать", command=self.draw, bg="#4CAF50", fg="white").pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        tk.Button(btn_frame, text="Очистить", command=self.clear, bg="#f44336", fg="white").pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)

        tk.Button(left_frame, text="Бенчмарк", command=self.run_benchmark, bg="#2196F3", fg="white").pack(fill=tk.X, pady=5)
        tk.Button(left_frame, text="Показать пример вычислений", command=self.show_calc_example).pack(fill=tk.X, pady=5)
        tk.Button(left_frame, text="Сохранить отчет", command=self.save_report).pack(fill=tk.X, pady=5)

        # Масштаб
        scale_frame = tk.Frame(left_frame)
        scale_frame.pack(fill=tk.X, pady=5)
        tk.Label(scale_frame, text="Масштаб:").pack(side=tk.LEFT)
        self.zoom_var = tk.IntVar(value=10)
        self.zoom_scale = tk.Scale(scale_frame, from_=2, to=30, orient=tk.HORIZONTAL,
                                   variable=self.zoom_var, command=self.on_zoom_change)
        self.zoom_scale.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Чекбоксы
        self.show_grid_var = tk.BooleanVar(value=True)
        tk.Checkbutton(left_frame, text="Показывать сетку", variable=self.show_grid_var,
                       command=self.on_toggle_grid).pack(anchor="w")
        self.show_axes_var = tk.BooleanVar(value=True)
        tk.Checkbutton(left_frame, text="Показывать оси", variable=self.show_axes_var,
                       command=self.on_toggle_axes).pack(anchor="w")

        # Правая панель с Canvas и Scrollbars
        right_frame = tk.Frame(self)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(right_frame, bg="white")
        h_scroll = tk.Scrollbar(right_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        v_scroll = tk.Scrollbar(right_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.config(xscrollcommand=h_scroll.set, yscrollcommand=v_scroll.set)

        h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.painter = GridPainter(self.canvas, self.virtual_grid, self.zoom_var.get())
        self.painter.show_grid = self.show_grid_var.get()
        self.painter.show_axes = self.show_axes_var.get()
        self.painter.draw()

        self.last_benchmark_results = None

    def get_line_coords(self):
        return (int(self.x0_entry.get()), int(self.y0_entry.get()),
                int(self.x1_entry.get()), int(self.y1_entry.get()))

    def get_circle_coords(self):
        return (int(self.xc_entry.get()), int(self.yc_entry.get()), int(self.r_entry.get()))

    def draw(self):
        self.virtual_grid.clear()
        algo = self.algo_var.get()
        try:
            if algo == "Пошаговый (линия)":
                x0, y0, x1, y1 = self.get_line_coords()
                RasterEngine.step_line(self.virtual_grid, x0, y0, x1, y1)
            elif algo == "ЦДА (линия)":
                x0, y0, x1, y1 = self.get_line_coords()
                RasterEngine.dda_line(self.virtual_grid, x0, y0, x1, y1)
            elif algo == "Брезенхем (линия)":
                x0, y0, x1, y1 = self.get_line_coords()
                RasterEngine.bresenham_line(self.virtual_grid, x0, y0, x1, y1)
            elif algo == "Брезенхем (окружность)":
                xc, yc, r = self.get_circle_coords()
                RasterEngine.bresenham_circle(self.virtual_grid, xc, yc, r)
            elif algo == "Ву (сглаживание)":
                x0, y0, x1, y1 = self.get_line_coords()
                RasterEngine.wu_line(self.virtual_grid, x0, y0, x1, y1)
            elif algo == "Кастл-Питвей (окружность)":
                xc, yc, r = self.get_circle_coords()
                RasterEngine.castle_piteway_circle(self.virtual_grid, xc, yc, r)
        except ValueError:
            messagebox.showerror("Ошибка", "Введите корректные целые числа.")
            return
        self.painter.draw()

    def clear(self):
        self.virtual_grid.clear()
        self.painter.draw()

    def on_zoom_change(self, value):
        self.painter.zoom = int(value)
        self.painter.draw()

    def on_toggle_grid(self):
        self.painter.show_grid = self.show_grid_var.get()
        self.painter.draw()

    def on_toggle_axes(self):
        self.painter.show_axes = self.show_axes_var.get()
        self.painter.draw()

    def show_calc_example(self):
        algo = self.algo_var.get()
        win = tk.Toplevel(self)
        win.title("Пример вычислений")
        text = tk.Text(win, width=80, height=30)
        text.pack(fill=tk.BOTH, expand=True)
        text.insert("end", f"Пример вычислений для алгоритма: {algo}\n\n")
        try:
            if algo == "ЦДА (линия)":
                x0, y0, x1, y1 = self.get_line_coords()
                text.insert("end", f"Отрезок: ({x0},{y0}) -> ({x1},{y1})\n")
                dx = x1 - x0
                dy = y1 - y0
                steps = max(abs(dx), abs(dy))
                text.insert("end", f"dx={dx}, dy={dy}, steps={steps}\n")
                x_inc = dx / steps if steps != 0 else 0
                y_inc = dy / steps if steps != 0 else 0
                text.insert("end", f"x_inc={x_inc:.4f}, y_inc={y_inc:.4f}\n")
                x = x0
                y = y0
                for i in range(min(steps + 1, 10)):
                    text.insert("end", f"Шаг {i}: x={x:.2f}, y={y:.2f} -> пиксель ({round(x)},{round(y)})\n")
                    x += x_inc
                    y += y_inc
                if steps + 1 > 10:
                    text.insert("end", f"... (всего шагов: {steps+1})\n")
            elif algo == "Брезенхем (линия)":
                x0, y0, x1, y1 = self.get_line_coords()
                text.insert("end", f"Отрезок: ({x0},{y0}) -> ({x1},{y1})\n")
                dx = abs(x1 - x0)
                dy = abs(y1 - y0)
                sx = 1 if x0 < x1 else -1
                sy = 1 if y0 < y1 else -1
                err = dx - dy
                text.insert("end", f"dx={dx}, dy={dy}, sx={sx}, sy={sy}, err={err}\n")
                x, y = x0, y0
                for i in range(20):
                    text.insert("end", f"Шаг {i}: пиксель ({x},{y}), err={err}\n")
                    if x == x1 and y == y1:
                        break
                    e2 = 2 * err
                    if e2 > -dy:
                        err -= dy
                        x += sx
                    if e2 < dx:
                        err += dx
                        y += sy
            elif algo == "Брезенхем (окружность)":
                xc, yc, r = self.get_circle_coords()
                text.insert("end", f"Окружность: центр ({xc},{yc}), радиус {r}\n")
                x = 0
                y = r
                d = 3 - 2 * r
                text.insert("end", f"Начало: x=0, y={r}, d={d}\n")
                step = 0
                while y >= x and step < 20:
                    text.insert("end", f"Шаг {step}: x={x}, y={y}, d={d} -> пиксели: "
                               f"({xc+x},{yc+y}), ({xc-x},{yc+y}), ({xc+x},{yc-y}), ({xc-x},{yc-y}), "
                               f"({xc+y},{yc+x}), ({xc-y},{yc+x}), ({xc+y},{yc-x}), ({xc-y},{yc-x})\n")
                    if d < 0:
                        d = d + 4 * x + 6
                    else:
                        d = d + 4 * (x - y) + 10
                        y -= 1
                    x += 1
                    step += 1
            else:
                text.insert("end", "Пример вычислений для этого алгоритма не реализован.\n")
        except ValueError:
            text.insert("end", "Ошибка: введите корректные целые числа.\n")
        text.config(state="disabled")

    def run_benchmark(self):
        self.benchmark_window = tk.Toplevel(self)
        self.benchmark_window.title("Бенчмарк")
        self.benchmark_window.geometry("800x600")

        self.benchmark_text = tk.Text(self.benchmark_window, height=12)
        self.benchmark_text.pack(fill=tk.X)
        self.benchmark_text.insert("end", "Запуск бенчмарка... Пожалуйста, подождите.\n")

        self.benchmark_canvas = tk.Canvas(self.benchmark_window, bg="white", width=750, height=400)
        self.benchmark_canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        threading.Thread(target=self._benchmark_thread, daemon=True).start()

    def _benchmark_thread(self):
        results = {}
        line_counts = [1000, 5000, 10000, 50000, 100000]
        bresenham_times = []
        dda_times = []
        for n in line_counts:
            lines = []
            for _ in range(n):
                x0 = random.randint(-500, 500)
                y0 = random.randint(-500, 500)
                x1 = random.randint(-500, 500)
                y1 = random.randint(-500, 500)
                lines.append((x0, y0, x1, y1))
            # Брезенхем
            grid = VirtualGrid(1000, 1000)
            start = time.perf_counter()
            for (x0, y0, x1, y1) in lines:
                RasterEngine.bresenham_line(grid, x0, y0, x1, y1)
            end = time.perf_counter()
            bresenham_times.append(end - start)
            # ЦДА
            grid = VirtualGrid(1000, 1000)
            start = time.perf_counter()
            for (x0, y0, x1, y1) in lines:
                RasterEngine.dda_line(grid, x0, y0, x1, y1)
            end = time.perf_counter()
            dda_times.append(end - start)
            self.after(0, lambda n=n, tb=bresenham_times[-1], td=dda_times[-1]:
                       self.benchmark_text.insert("end", f"Линии {n} шт.: Брезенхем {tb:.4f} с, ЦДА {td:.4f} с\n"))
        # Окружности
        circle_count = 50000
        grid = VirtualGrid(1000, 1000)
        circles = []
        for _ in range(circle_count):
            xc = random.randint(-500, 500)
            yc = random.randint(-500, 500)
            r = random.randint(1, 100)
            circles.append((xc, yc, r))
        start = time.perf_counter()
        for (xc, yc, r) in circles:
            RasterEngine.bresenham_circle(grid, xc, yc, r)
        end = time.perf_counter()
        circle_time = end - start
        self.after(0, lambda: self.benchmark_text.insert("end", f"Окружности {circle_count} шт.: Брезенхем {circle_time:.4f} с\n"))

        results['line_counts'] = line_counts
        results['bresenham_times'] = bresenham_times
        results['dda_times'] = dda_times
        results['circle_count'] = circle_count
        results['circle_time'] = circle_time
        self.last_benchmark_results = results
        self.after(0, lambda: self._finish_benchmark(results))

    def _finish_benchmark(self, results):
        self.benchmark_text.insert("end", "Бенчмарк завершен.\n")
        self._draw_benchmark_graph(results)

    def _draw_benchmark_graph(self, results):
        canvas = self.benchmark_canvas
        canvas.delete("all")
        w = 750
        h = 400
        margin = 60
        canvas.create_line(margin, h - margin, w - margin, h - margin, arrow="last", width=2)
        canvas.create_line(margin, h - margin, margin, margin, arrow="last", width=2)
        canvas.create_text(w - margin + 10, h - margin, text="N", anchor="w", font=("Arial", 12, "bold"))
        canvas.create_text(margin, margin - 10, text="t, с", anchor="s", font=("Arial", 12, "bold"))

        line_counts = results['line_counts']
        bres_times = results['bresenham_times']
        dda_times = results['dda_times']
        circle_count = results['circle_count']
        circle_time = results['circle_time']

        max_n = max(line_counts + [circle_count])
        max_t = max(bres_times + dda_times + [circle_time]) * 1.1

        def to_x(n):
            return margin + (n / max_n) * (w - 2 * margin)

        def to_y(t):
            return h - margin - (t / max_t) * (h - 2 * margin)

        # Брезенхем
        points_b = [(to_x(n), to_y(t)) for n, t in zip(line_counts, bres_times)]
        for i in range(len(points_b) - 1):
            canvas.create_line(points_b[i][0], points_b[i][1], points_b[i + 1][0], points_b[i + 1][1], fill="blue", width=2)
        for x, y in points_b:
            canvas.create_oval(x - 4, y - 4, x + 4, y + 4, fill="blue")
        canvas.create_text(to_x(line_counts[-1]) + 10, to_y(bres_times[-1]), text="Брезенхем", anchor="w", fill="blue")

        # ЦДА
        points_d = [(to_x(n), to_y(t)) for n, t in zip(line_counts, dda_times)]
        for i in range(len(points_d) - 1):
            canvas.create_line(points_d[i][0], points_d[i][1], points_d[i + 1][0], points_d[i + 1][1], fill="green", width=2)
        for x, y in points_d:
            canvas.create_oval(x - 4, y - 4, x + 4, y + 4, fill="green")
        canvas.create_text(to_x(line_counts[-1]) + 10, to_y(dda_times[-1]), text="ЦДА", anchor="w", fill="green")

        # Окружности
        cx = to_x(circle_count)
        cy = to_y(circle_time)
        canvas.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, fill="red")
        canvas.create_text(cx + 10, cy, text="Окружности", anchor="w", fill="red")

        # Подписи осей
        canvas.create_text(margin, h - margin + 15, text="0", anchor="n")
        canvas.create_text(to_x(max_n), h - margin + 15, text=str(max_n), anchor="n")
        canvas.create_text(margin - 10, margin, text=f"{max_t:.3f}", anchor="e")
        canvas.create_text(margin - 10, h - margin, text="0", anchor="e")

    def save_report(self):
        filename = filedialog.asksaveasfilename(defaultextension=".txt",
                                                filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if not filename:
            return
        with open(filename, "w", encoding="utf-8") as f:
            f.write("Отчет по лабораторной работе №4\n")
            f.write("Базовые растровые алгоритмы\n\n")
            f.write("Реализованные алгоритмы:\n")
            f.write("- Пошаговый алгоритм (линия)\n")
            f.write("- ЦДА (линия)\n")
            f.write("- Брезенхем для линии (все 8 октантов)\n")
            f.write("- Брезенхем для окружности (все 8 октантов)\n")
            f.write("- Ву (сглаживание линий)\n")
            f.write("- Кастл-Питвей для окружности (целочисленный)\n\n")
            f.write("Привязка координат: каждый пиксель виртуального растра соответствует квадрату на экране размером zoom x zoom. "
                    "Начало координат (0,0) расположено в центре сетки. Логические координаты (x,y) преобразуются в индексы массива: "
                    "gx = x + offset_x, gy = y + offset_y, где offset_x = width//2, offset_y = height//2.\n\n")
            if self.last_benchmark_results:
                res = self.last_benchmark_results
                f.write("Результаты бенчмарка:\n")
                f.write("Линии:\n")
                for n, tb, td in zip(res['line_counts'], res['bresenham_times'], res['dda_times']):
                    f.write(f"  {n} отрезков: Брезенхем {tb:.4f} с, ЦДА {td:.4f} с\n")
                f.write(f"Окружности: {res['circle_count']} шт., время: {res['circle_time']:.4f} с\n")
                f.write("\nАнализ: ЦДА медленнее Брезенхема из-за использования вещественной арифметики (деление, сложение float), "
                        "в то время как Брезенхем использует только целочисленные операции, что существенно быстрее.\n")
            else:
                f.write("Бенчмарк не запускался.\n")
        messagebox.showinfo("Сохранение", f"Отчет сохранен в {filename}")

if __name__ == "__main__":
    app = App()
    app.mainloop()