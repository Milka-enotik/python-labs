import cv2
import numpy as np
import matplotlib.pyplot as plt
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
from scipy.ndimage import percentile_filter


class ImageProcessingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Лабораторная работа 3: Обработка изображений")
        self.root.geometry("1000x800")

        self.image = None
        self.original_image = None
        self.image_path = None
        self.tk_image = None

        # --- GUI Elements ---
        btn_frame = tk.Frame(root, width=220, bg="#f0f0f0")
        btn_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        tk.Button(btn_frame, text="Загрузить изображение", command=self.load_image,
                  bg="#4CAF50", fg="white", font=("Arial", 10, "bold")).pack(pady=10, fill=tk.X)

        tk.Label(btn_frame, text="--- Контраст и Гистограмма ---", font=("Arial", 9, "italic"), bg="#f0f0f0").pack(
            pady=5)
        tk.Button(btn_frame, text="Показать гистограммы", command=self.show_histograms).pack(pady=5, fill=tk.X)
        tk.Button(btn_frame, text="Линейное контрастирование", command=self.apply_linear_contrast).pack(pady=5,
                                                                                                        fill=tk.X)
        tk.Button(btn_frame, text="Эквализация (RGB)", command=lambda: self.apply_equalization('RGB')).pack(pady=5,
                                                                                                            fill=tk.X)
        tk.Button(btn_frame, text="Эквализация (HSV)", command=lambda: self.apply_equalization('HSV')).pack(pady=5,
                                                                                                            fill=tk.X)

        tk.Label(btn_frame, text="--- Порядковые статистики ---", font=("Arial", 9, "italic"), bg="#f0f0f0").pack(
            pady=10)
        tk.Button(btn_frame, text="Медианный фильтр (3x3)", command=lambda: self.apply_median(3)).pack(pady=5,
                                                                                                       fill=tk.X)
        tk.Button(btn_frame, text="Фильтр минимума (3x3)", command=lambda: self.apply_min_max('min')).pack(pady=5,
                                                                                                           fill=tk.X)
        tk.Button(btn_frame, text="Фильтр максимума (3x3)", command=lambda: self.apply_min_max('max')).pack(pady=5,
                                                                                                            fill=tk.X)
        tk.Button(btn_frame, text="Перцентильный (25%)", command=lambda: self.apply_percentile(25)).pack(pady=5,
                                                                                                         fill=tk.X)

        tk.Button(btn_frame, text="Сбросить (Оригинал)", command=self.reset_image,
                  bg="#f44336", fg="white", font=("Arial", 10)).pack(pady=20, fill=tk.X)

        self.canvas = tk.Canvas(root, bg="gray")
        self.canvas.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

    def load_image(self):
        file_path = filedialog.askopenfilename(filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp")])
        if file_path:
            self.image_path = file_path
            try:
                # Загружаем через PIL, чтобы избежать ошибки с русскими буквами в пути
                pil_img = Image.open(file_path).convert('RGB')
                # Конвертируем из RGB (PIL) в BGR (OpenCV)
                self.original_image = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

                self.image = self.original_image.copy()
                self.display_image()
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось загрузить изображение:\n{e}")

    def display_image(self):
        if self.image is not None:
            img_rgb = cv2.cvtColor(self.image, cv2.COLOR_BGR2RGB)
            img_pil = Image.fromarray(img_rgb)

            canvas_width = self.canvas.winfo_width()
            canvas_height = self.canvas.winfo_height()

            if canvas_width < 10 or canvas_height < 10:
                canvas_width, canvas_height = 750, 750

            img_pil.thumbnail((canvas_width, canvas_height), Image.Resampling.LANCZOS)

            self.tk_image = ImageTk.PhotoImage(img_pil)
            self.canvas.delete("all")
            self.canvas.create_image(canvas_width // 2, canvas_height // 2, anchor=tk.CENTER, image=self.tk_image)

    def reset_image(self):
        if self.original_image is not None:
            self.image = self.original_image.copy()
            self.display_image()

    # --- МЕТОДЫ ОБРАБОТКИ ---

    def apply_linear_contrast(self):
        if self.image is None: return
        hsv = cv2.cvtColor(self.image, cv2.COLOR_BGR2HSV)
        v_channel = hsv[:, :, 2]

        min_val = np.min(v_channel)
        max_val = np.max(v_channel)

        if max_val - min_val != 0:
            stretched_v = (v_channel.astype(np.float32) - min_val) * (255.0 / (max_val - min_val))
            hsv[:, :, 2] = np.clip(stretched_v, 0, 255).astype(np.uint8)
            self.image = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
            self.display_image()

    def apply_equalization(self, mode):
        if self.image is None: return

        if mode == 'RGB':
            channels = cv2.split(self.image)
            eq_channels = [cv2.equalizeHist(ch) for ch in channels]
            self.image = cv2.merge(eq_channels)

        elif mode == 'HSV':
            hsv = cv2.cvtColor(self.image, cv2.COLOR_BGR2HSV)
            hsv[:, :, 2] = cv2.equalizeHist(hsv[:, :, 2])
            self.image = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)

        self.display_image()

    def show_histograms(self):
        if self.image is None: return

        plt.figure(figsize=(12, 5))

        plt.subplot(1, 2, 1)
        colors = ('b', 'g', 'r')
        for i, col in enumerate(colors):
            hist = cv2.calcHist([self.original_image], [i], None, [256], [0, 256])
            plt.plot(hist, color=col)
        plt.title("Гистограмма оригинала (RGB)")
        plt.xlim([0, 256])

        plt.subplot(1, 2, 2)
        for i, col in enumerate(colors):
            hist = cv2.calcHist([self.image], [i], None, [256], [0, 256])
            plt.plot(hist, color=col)
        plt.title("Текущая гистограмма (RGB)")
        plt.xlim([0, 256])

        plt.tight_layout()
        plt.show()

    def apply_median(self, ksize):
        if self.image is None: return
        self.image = cv2.medianBlur(self.image, ksize)
        self.display_image()

    def apply_min_max(self, mode):
        if self.image is None: return
        kernel = np.ones((3, 3), np.uint8)
        if mode == 'min':
            self.image = cv2.erode(self.image, kernel)
        else:
            self.image = cv2.dilate(self.image, kernel)
        self.display_image()

    def apply_percentile(self, percentile_val):
        if self.image is None: return
        channels = cv2.split(self.image)
        filtered_channels = []
        for ch in channels:
            filtered = percentile_filter(ch, percentile=percentile_val, size=3)
            filtered_channels.append(filtered)
        self.image = cv2.merge(filtered_channels)
        self.display_image()


if __name__ == "__main__":
    root = tk.Tk()
    app = ImageProcessingApp(root)
    root.update()
    root.mainloop()