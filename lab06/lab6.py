import math
import random
import struct
import zlib
import base64
import tkinter as tk
from tkinter import ttk

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# ==============================================================================
# РУЧНАЯ МАТЕМАТИКА 4x4 И ВЕКТОРОВ (без сторонних мат. библиотек)
# ==============================================================================

def mat_identity():
    return [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0]
    ]

def mat_mul(A, B):
    res = [[0.0] * 4 for _ in range(4)]
    for i in range(4):
        for j in range(4):
            s = 0.0
            for k in range(4):
                s += A[i][k] * B[k][j]
            res[i][j] = s
    return res

def mat_vec_mul(M, v):
    return [
        M[0][0]*v[0] + M[0][1]*v[1] + M[0][2]*v[2] + M[0][3]*v[3],
        M[1][0]*v[0] + M[1][1]*v[1] + M[1][2]*v[2] + M[1][3]*v[3],
        M[2][0]*v[0] + M[2][1]*v[1] + M[2][2]*v[2] + M[2][3]*v[3],
        M[3][0]*v[0] + M[3][1]*v[1] + M[3][2]*v[2] + M[3][3]*v[3]
    ]

def mat_det3(M):
    return (
        M[0][0] * (M[1][1]*M[2][2] - M[1][2]*M[2][1]) -
        M[0][1] * (M[1][0]*M[2][2] - M[1][2]*M[2][0]) +
        M[0][2] * (M[1][0]*M[2][1] - M[1][1]*M[2][0])
    )

def vec_sub(a, b):
    return [a[0]-b[0], a[1]-b[1], a[2]-b[2]]

def vec_add(a, b):
    return [a[0]+b[0], a[1]+b[1], a[2]+b[2]]

def vec_dot(a, b):
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]

def vec_cross(a, b):
    return [
        a[1]*b[2] - a[2]*b[1],
        a[2]*b[0] - a[0]*b[2],
        a[0]*b[1] - a[1]*b[0]
    ]

def vec_len(a):
    return math.sqrt(a[0]*a[0] + a[1]*a[1] + a[2]*a[2])

def vec_norm(a):
    l = vec_len(a)
    if l < 1e-12:
        return [0.0, 0.0, 1.0]
    return [a[0]/l, a[1]/l, a[2]/l]

def mat_translate(tx, ty, tz):
    return [
        [1.0, 0.0, 0.0, tx],
        [0.0, 1.0, 0.0, ty],
        [0.0, 0.0, 1.0, tz],
        [0.0, 0.0, 0.0, 1.0]
    ]

def mat_scale(sx, sy, sz):
    return [
        [sx,  0.0, 0.0, 0.0],
        [0.0, sy,  0.0, 0.0],
        [0.0, 0.0, sz,  0.0],
        [0.0, 0.0, 0.0, 1.0]
    ]

def mat_rot_x(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, c,  -s,   0.0],
        [0.0, s,   c,   0.0],
        [0.0, 0.0, 0.0, 1.0]
    ]

def mat_rot_y(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return [
        [c,   0.0, s,   0.0],
        [0.0, 1.0, 0.0, 0.0],
        [-s,  0.0, c,   0.0],
        [0.0, 0.0, 0.0, 1.0]
    ]

def mat_rot_z(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return [
        [c,  -s,   0.0, 0.0],
        [s,   c,   0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0]
    ]

def mat_rot_rodrigues(ux, uy, uz, deg):
    l = math.sqrt(ux*ux + uy*uy + uz*uz)
    if l < 1e-12:
        return mat_identity()
    ux, uy, uz = ux/l, uy/l, uz/l
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    t = 1.0 - c
    return [
        [t*ux*ux + c,      t*ux*uy - s*uz, t*ux*uz + s*uy, 0.0],
        [t*ux*uy + s*uz,   t*uy*uy + c,    t*uy*uz - s*ux, 0.0],
        [t*ux*uz - s*uy,   t*uy*uz + s*ux, t*uz*uz + c,    0.0],
        [0.0,              0.0,            0.0,            1.0]
    ]

def mat_rot_arbitrary_axis(p1, p2, deg):
    u = vec_sub(p2, p1)
    R = mat_rot_rodrigues(u[0], u[1], u[2], deg)
    T1 = mat_translate(-p1[0], -p1[1], -p1[2])
    T2 = mat_translate(p1[0], p1[1], p1[2])
    return mat_mul(T2, mat_mul(R, T1))

def mat_look_at(eye, target, up):
    z_axis = vec_norm(vec_sub(eye, target))
    x_axis = vec_norm(vec_cross(up, z_axis))
    y_axis = vec_cross(z_axis, x_axis)
    return [
        [x_axis[0], x_axis[1], x_axis[2], -vec_dot(x_axis, eye)],
        [y_axis[0], y_axis[1], y_axis[2], -vec_dot(y_axis, eye)],
        [z_axis[0], z_axis[1], z_axis[2], -vec_dot(z_axis, eye)],
        [0.0,       0.0,       0.0,       1.0]
    ]

def mat_perspective(fov_deg, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fov_deg) / 2.0)
    return [
        [f / aspect, 0.0, 0.0,                          0.0],
        [0.0,        f,   0.0,                          0.0],
        [0.0,        0.0, (far + near)/(near - far),    (2.0 * far * near)/(near - far)],
        [0.0,        0.0, -1.0,                         0.0]
    ]

# ==============================================================================
# ТРИАНГУЛЯЦИЯ: EAR CLIPPING (для буквы М) и ANNULUS (для детали с отверстием)
# ==============================================================================

def triangulate_polygon_ear_clipping(pts_2d):
    """
    Триангуляция простого невыпуклого CCW-полигона методом отрезания ушей
    (Ear Clipping). Не добавляет новых вершин. Возвращает n-2 троек индексов (CCW).
    """
    n = len(pts_2d)
    if n < 3:
        return []
    indices = list(range(n))
    tris = []

    def cross2(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])

    def point_in_tri(p, a, b, c):
        c1 = cross2(a, b, p)
        c2 = cross2(b, c, p)
        c3 = cross2(c, a, p)
        return c1 >= -1e-9 and c2 >= -1e-9 and c3 >= -1e-9

    guard = 0
    while len(indices) > 3 and guard < 2000:
        guard += 1
        ear_found = False
        m = len(indices)
        for i in range(m):
            i_prev = indices[(i - 1) % m]
            i_curr = indices[i]
            i_next = indices[(i + 1) % m]
            a, b, c = pts_2d[i_prev], pts_2d[i_curr], pts_2d[i_next]
            if cross2(a, b, c) <= 1e-9:
                continue  # вогнутая или коллинеарная вершина
            has_inside = False
            for j in range(m):
                idx_j = indices[j]
                if idx_j in (i_prev, i_curr, i_next):
                    continue
                if point_in_tri(pts_2d[idx_j], a, b, c):
                    has_inside = True
                    break
            if not has_inside:
                tris.append((i_prev, i_curr, i_next))
                indices.pop(i)
                ear_found = True
                break
        if not ear_found:
            # Fallback на случай численных погрешностей: срезаем первую выпуклую вершину
            for i in range(m):
                i_prev = indices[(i - 1) % m]
                i_curr = indices[i]
                i_next = indices[(i + 1) % m]
                if cross2(pts_2d[i_prev], pts_2d[i_curr], pts_2d[i_next]) > 1e-9:
                    tris.append((i_prev, i_curr, i_next))
                    indices.pop(i)
                    ear_found = True
                    break
            if not ear_found:
                break
    if len(indices) == 3:
        tris.append((indices[0], indices[1], indices[2]))
    return tris

def triangulate_annulus_ccw(outer_pts_2d, inner_pts_2d):
    """
    Триангуляция плоского кольца (annulus) между внешним CCW-контуром (P вершин)
    и внутренним CCW-контуром отверстия (Q вершин) без добавления новых вершин.
    """
    P = len(outer_pts_2d)
    Q = len(inner_pts_2d)

    def polar_angle(pt):
        a = math.atan2(pt[1], pt[0])
        return a if a >= 0 else a + 2.0 * math.pi

    ang_o = [polar_angle(p) for p in outer_pts_2d]
    ang_i = [polar_angle(p) for p in inner_pts_2d]

    i0 = min(range(P), key=lambda k: ang_o[k])
    j0 = min(range(Q), key=lambda k: ang_i[k])

    o_seq, o_ang = [], []
    for k in range(P + 1):
        idx = (i0 + k) % P
        wrap = 2.0 * math.pi * ((i0 + k) // P)
        o_seq.append(idx)
        o_ang.append(ang_o[idx] + wrap)

    i_seq, i_ang = [], []
    for k in range(Q + 1):
        idx = (j0 + k) % Q
        wrap = 2.0 * math.pi * ((j0 + k) // Q)
        i_seq.append(idx)
        i_ang.append(ang_i[idx] + wrap)

    tris = []
    a, b = 0, 0
    while a < P or b < Q:
        if a < P and (b == Q or o_ang[a + 1] <= i_ang[b + 1]):
            tris.append((o_seq[a], o_seq[a + 1], P + i_seq[b]))
            a += 1
        else:
            tris.append((o_seq[a], P + i_seq[b + 1], P + i_seq[b]))
            b += 1
    return tris

# ==============================================================================
# ГЕНЕРАЦИЯ 3D-МОДЕЛИ: РЕЖИМ 1 ("Буква М") и РЕЖИМ 2 ("Деталь по Seed")
# ==============================================================================

def generate_mesh(seed=42, mode="letter", letter="М"):
    """
    mode == "letter": Трехмерная буква фамилии «М» (12-вершинный контур блочной М,
                      Ear Clipping крышек, экструзия + закрутка/конусность, g=0, V-E+F=2)
    mode == "gear"  : Процедурный зубчатый фланец по Seed (PDF 10A, сквозное отверстие,
                      винтовая закрутка, g=1, V-E+F=0)
    """
    rng = random.Random(seed)

    if mode == "letter":
        # Классический 12-вершинный CCW-контур блочной буквы «М»
        # Прямые вертикальные стойки, два верхних пика, центральная V-впадина и нижний вырез
        outer_front_2d = [
            (-90.0, -75.0),  # 0: низ левой стойки (внешний)
            (-50.0, -75.0),  # 1: низ левой стойки (внутренний)
            (-50.0,  18.0),  # 2: внутренний угол левой стойки
            (  0.0, -38.0),  # 3: нижний угол центральной V-образной впадины
            ( 50.0,  18.0),  # 4: внутренний угол правой стойки
            ( 50.0, -75.0),  # 5: низ правой стойки (внутренний)
            ( 90.0, -75.0),  # 6: низ правой стойки (внешний)
            ( 90.0,  75.0),  # 7: верх правой стойки (внешний)
            ( 50.0,  75.0),  # 8: верх правой стойки (внутренний)
            (  0.0, -12.0),  # 9: вершина верхней V-образной впадины
            (-50.0,  75.0),  # 10: верх левой стойки (внутренний)
            (-90.0,  75.0),  # 11: верх левой стойки (внешний)
        ]
        P = len(outer_front_2d)
        Q = 0
        H = rng.uniform(45.0, 65.0)
        alpha_twist_deg = rng.uniform(10.0, 28.0)  # умеренная закрутка, чтобы М оставалась узнаваемой
        k_taper = rng.uniform(0.84, 0.96)
        M = 0
        r_hole = 0.0
        dx = dy = 0.0
        R_in = 0.0
        genus = 0

        def transform_back(pt):
            x, y = pt
            x_s, y_s = x * k_taper, y * k_taper
            a = math.radians(alpha_twist_deg)
            return (
                x_s * math.cos(a) - y_s * math.sin(a),
                x_s * math.sin(a) + y_s * math.cos(a)
            )

        outer_back_2d = [transform_back(p) for p in outer_front_2d]

        # Вершины: 0..P-1 передние (Z=0), P..2P-1 задние (Z=H)
        vertices = []
        for x, y in outer_front_2d:
            vertices.append([x, y, 0.0, 1.0])
        for x, y in outer_back_2d:
            vertices.append([x, y, H, 1.0])

        triangles = []

        # 1. Боковые стенки буквы М (CCW наружу)
        for i in range(P):
            i_next = (i + 1) % P
            f_i = i
            f_next = i_next
            b_i = P + i
            b_next = P + i_next
            triangles.append((f_i, f_next, b_i))
            triangles.append((f_next, b_next, b_i))

        # 2. Передняя крышка (Z=0, нормаль -Z -> обратный обход)
        front_cap = triangulate_polygon_ear_clipping(outer_front_2d)
        for a, b, c in front_cap:
            triangles.append((a, c, b))

        # 3. Задняя крышка (Z=H, нормаль +Z -> прямой CCW обход)
        back_cap = triangulate_polygon_ear_clipping(outer_back_2d)
        for a, b, c in back_cap:
            triangles.append((P + a, P + b, P + c))

    else:
        # Процедурный зубчатый фланец по Seed (PDF 10A, род g=1)
        N = rng.choice([5, 6, 7, 8])
        M = rng.choice([3, 4, 5, 6])
        R_out = 100.0
        R_in = rng.uniform(55.0, 75.0)
        r_hole = rng.uniform(25.0, 0.55 * R_in)
        max_shift = max(0.0, R_in - r_hole - 8.0)
        dx = rng.uniform(-min(12.0, max_shift), min(12.0, max_shift))
        dy = rng.uniform(-min(12.0, max_shift), min(12.0, max_shift))
        H = rng.uniform(40.0, 80.0)
        alpha_twist_deg = rng.uniform(15.0, 45.0)
        k_taper = rng.uniform(0.75, 0.95)
        genus = 1

        P = 2 * N
        outer_front_2d = []
        for k in range(P):
            ang = 2.0 * math.pi * k / P
            rad = R_out if k % 2 == 0 else R_in
            outer_front_2d.append((rad * math.cos(ang), rad * math.sin(ang)))

        Q = M
        inner_front_2d = []
        phase = rng.uniform(0.0, 2.0 * math.pi / Q)
        for j in range(Q):
            ang = phase + 2.0 * math.pi * j / Q
            inner_front_2d.append((r_hole * math.cos(ang) + dx, r_hole * math.sin(ang) + dy))

        def transform_back(pt):
            x, y = pt
            x_s, y_s = x * k_taper, y * k_taper
            a = math.radians(alpha_twist_deg)
            return (
                x_s * math.cos(a) - y_s * math.sin(a),
                x_s * math.sin(a) + y_s * math.cos(a)
            )

        outer_back_2d = [transform_back(p) for p in outer_front_2d]
        inner_back_2d = [transform_back(p) for p in inner_front_2d]

        vertices = []
        for x, y in outer_front_2d:
            vertices.append([x, y, 0.0, 1.0])
        for x, y in inner_front_2d:
            vertices.append([x, y, 0.0, 1.0])
        for x, y in outer_back_2d:
            vertices.append([x, y, H, 1.0])
        for x, y in inner_back_2d:
            vertices.append([x, y, H, 1.0])

        triangles = []

        # Внешние стенки
        for i in range(P):
            i_next = (i + 1) % P
            triangles.append((i, i_next, P + Q + i))
            triangles.append((i_next, P + Q + i_next, P + Q + i))

        # Внутренние стенки отверстия (обход внутрь)
        for j in range(Q):
            j_next = (j + 1) % Q
            hf_j, hf_next = P + j, P + j_next
            hb_j, hb_next = 2 * P + Q + j, 2 * P + Q + j_next
            triangles.append((hf_j, hb_j, hf_next))
            triangles.append((hf_next, hb_j, hb_next))

        # Передняя крышка (Z=0, -Z)
        for a, b, c in triangulate_annulus_ccw(outer_front_2d, inner_front_2d):
            triangles.append((a, c, b))

        # Задняя крышка (Z=H, +Z)
        for a, b, c in triangulate_annulus_ccw(outer_back_2d, inner_back_2d):
            ga = P + Q + a
            gb = P + Q + b
            gc = 2 * P + Q + (c - P)
            triangles.append((ga, gb, gc))

    edge_set = set()
    for a, b, c in triangles:
        for u, v in ((a, b), (b, c), (c, a)):
            if u > v:
                u, v = v, u
            edge_set.add((u, v))
    edges = list(edge_set)

    params = {
        "N": P // 2, "M": M, "R_out": 100.0, "R_in": R_in, "r_hole": r_hole,
        "dx": dx, "dy": dy, "H": H, "alpha_twist": alpha_twist_deg,
        "k_taper": k_taper, "P": P, "Q": Q, "mode": mode, "letter": letter,
        "genus": genus
    }
    return vertices, triangles, edges, params

# ==============================================================================
# ГЛАВНОЕ ПРИЛОЖЕНИЕ
# ==============================================================================

class Lab6App:
    def __init__(self, root):
        self.root = root
        self.root.title("ЛР №6: Выбор режима — Буква «М» (ЛР 6) / Деталь по Seed (PDF 10A)")
        self.root.geometry("1360x860")

        # Выбор режима:
        # "1. Буква фамилии М (ЛР 6)"  ИЛИ  "2. Деталь по Seed (PDF 10A)"
        self.mode_display = tk.StringVar(value="1. Буква фамилии М (ЛР 6)")
        self.seed_var = tk.IntVar(value=42)
        self.letter_var = tk.StringVar(value="М")
        self.render_mode_var = tk.StringVar(value="solid")

        # Преобразования
        self.tx = tk.DoubleVar(value=0.0)
        self.ty = tk.DoubleVar(value=0.0)
        self.tz = tk.DoubleVar(value=0.0)

        self.sx = tk.DoubleVar(value=1.0)
        self.sy = tk.DoubleVar(value=1.0)
        self.sz = tk.DoubleVar(value=1.0)

        self.rx = tk.DoubleVar(value=0.0)
        self.ry = tk.DoubleVar(value=0.0)
        self.rz = tk.DoubleVar(value=0.0)

        # Ось P1-P2
        self.p1x = tk.DoubleVar(value=-60.0)
        self.p1y = tk.DoubleVar(value=0.0)
        self.p1z = tk.DoubleVar(value=0.0)
        self.p2x = tk.DoubleVar(value=60.0)
        self.p2y = tk.DoubleVar(value=20.0)
        self.p2z = tk.DoubleVar(value=40.0)
        self.axis_angle = tk.DoubleVar(value=0.0)

        # Свет
        self.light_x = tk.DoubleVar(value=200.0)
        self.light_y = tk.DoubleVar(value=250.0)
        self.light_z = tk.DoubleVar(value=350.0)

        # Камера
        self.cam_yaw = 30.0
        self.cam_pitch = 20.0
        self.cam_dist = 340.0
        self.last_mouse = None

        self.vertices = []
        self.triangles = []
        self.edges = []
        self.params = {}
        self.M = mat_identity()

        self.vp_w = 430
        self.vp_h = 380

        self._build_ui()
        self.regenerate()
        self.update_all()

    def _build_ui(self):
        ctrl_frame = ttk.Frame(self.root, width=350, padding=6)
        ctrl_frame.pack(side=tk.LEFT, fill=tk.Y)

        # 1. Выбор варианта/режима и генерация
        gen_lf = ttk.LabelFrame(ctrl_frame, text="1. Выбор объекта и генерация", padding=5)
        gen_lf.pack(fill=tk.X, pady=3)

        ttk.Label(gen_lf, text="Режим работы:").grid(row=0, column=0, sticky=tk.W, pady=2)
        cb_mode = ttk.Combobox(
            gen_lf, textvariable=self.mode_display,
            values=("1. Буква фамилии М (ЛР 6)", "2. Деталь по Seed (PDF 10A)"),
            width=24, state="readonly"
        )
        cb_mode.grid(row=0, column=1, columnspan=2, sticky=tk.EW, pady=2)
        cb_mode.bind("<<ComboboxSelected>>", lambda _: self.regenerate())

        ttk.Label(gen_lf, text="Seed (для детали / закрутки М):").grid(row=1, column=0, columnspan=2, sticky=tk.W)
        ttk.Entry(gen_lf, textvariable=self.seed_var, width=8).grid(row=1, column=2, sticky=tk.E, pady=2)

        ttk.Label(gen_lf, text="Буква фамилии:").grid(row=2, column=0, sticky=tk.W)
        ttk.Entry(gen_lf, textvariable=self.letter_var, width=6).grid(row=2, column=1, sticky=tk.W)
        ttk.Label(gen_lf, text="(по вар. «М»)").grid(row=2, column=2, sticky=tk.W)

        ttk.Label(gen_lf, text="Режим рендера:").grid(row=3, column=0, sticky=tk.W, pady=2)
        ttk.Combobox(
            gen_lf, textvariable=self.render_mode_var,
            values=("solid", "wireframe"), width=10, state="readonly"
        ).grid(row=3, column=1, sticky=tk.W)
        ttk.Button(gen_lf, text="Сгенерировать", command=self.regenerate).grid(row=3, column=2, sticky=tk.EW, padx=2)

        # 2. Базовые преобразования
        tr_lf = ttk.LabelFrame(ctrl_frame, text="2. Перенос / Масштаб / Повороты", padding=5)
        tr_lf.pack(fill=tk.X, pady=3)

        def add_slider(parent, row, label, var, from_, to):
            ttk.Label(parent, text=label, width=10).grid(row=row, column=0, sticky=tk.W)
            sc = ttk.Scale(parent, variable=var, from_=from_, to=to, orient=tk.HORIZONTAL, length=145,
                           command=lambda _: self.update_all())
            sc.grid(row=row, column=1, columnspan=2, sticky=tk.EW)
            ent = ttk.Entry(parent, textvariable=var, width=7)
            ent.grid(row=row, column=3, padx=2)
            ent.bind("<Return>", lambda _: self.update_all())

        add_slider(tr_lf, 0, "Перенос X:", self.tx, -150, 150)
        add_slider(tr_lf, 1, "Перенос Y:", self.ty, -150, 150)
        add_slider(tr_lf, 2, "Перенос Z:", self.tz, -150, 150)
        add_slider(tr_lf, 3, "Масш. X:", self.sx, -2.5, 2.5)
        add_slider(tr_lf, 4, "Масш. Y:", self.sy, -2.5, 2.5)
        add_slider(tr_lf, 5, "Масш. Z:", self.sz, -2.5, 2.5)
        add_slider(tr_lf, 6, "Поворот X:", self.rx, -180, 180)
        add_slider(tr_lf, 7, "Поворот Y:", self.ry, -180, 180)
        add_slider(tr_lf, 8, "Поворот Z:", self.rz, -180, 180)

        # 3. Вращение вокруг произвольной оси
        ax_lf = ttk.LabelFrame(ctrl_frame, text="3. Ось P1-P2 (Родриг + T(-P1)RT(P1))", padding=5)
        ax_lf.pack(fill=tk.X, pady=3)

        for r_idx, (name, v1, v2, v3) in enumerate([
            ("P1 (x,y,z):", self.p1x, self.p1y, self.p1z),
            ("P2 (x,y,z):", self.p2x, self.p2y, self.p2z),
        ]):
            ttk.Label(ax_lf, text=name).grid(row=r_idx, column=0, sticky=tk.W)
            for c_idx, v in enumerate((v1, v2, v3)):
                e = ttk.Entry(ax_lf, textvariable=v, width=6)
                e.grid(row=r_idx, column=c_idx+1, padx=1)
                e.bind("<Return>", lambda _: self.update_all())

        ttk.Label(ax_lf, text="Угол θ (°):").grid(row=2, column=0, sticky=tk.W, pady=3)
        sc_ax = ttk.Scale(ax_lf, variable=self.axis_angle, from_=-180, to=180, orient=tk.HORIZONTAL,
                          command=lambda _: self.update_all())
        sc_ax.grid(row=2, column=1, columnspan=2, sticky=tk.EW)
        ttk.Entry(ax_lf, textvariable=self.axis_angle, width=6).grid(row=2, column=3)

        # 4. Свет и сброс
        lf_light = ttk.LabelFrame(ctrl_frame, text="4. Источник света (Lambert) и Сброс", padding=5)
        lf_light.pack(fill=tk.X, pady=3)
        ttk.Label(lf_light, text="L (x,y,z):").grid(row=0, column=0, sticky=tk.W)
        for c_idx, v in enumerate((self.light_x, self.light_y, self.light_z)):
            e = ttk.Entry(lf_light, textvariable=v, width=6)
            e.grid(row=0, column=c_idx+1, padx=1)
            e.bind("<Return>", lambda _: self.update_all())
        ttk.Button(lf_light, text="Сброс преобразований (E)", command=self.reset_transforms).grid(
            row=1, column=0, columnspan=4, sticky=tk.EW, pady=4)

        # 5. Матрица 4x4
        mat_lf = ttk.LabelFrame(ctrl_frame, text="Итоговая матрица моделирования 4×4 (M)", padding=4)
        mat_lf.pack(fill=tk.X, pady=3)
        self.mat_labels = [[None]*4 for _ in range(4)]
        for r in range(4):
            for c in range(4):
                lbl = ttk.Label(mat_lf, text="0.00", width=8, relief=tk.SUNKEN, anchor=tk.E, font=("Consolas", 9))
                lbl.grid(row=r, column=c, padx=1, pady=1)
                self.mat_labels[r][c] = lbl

        # 6. Самодиагностика
        info_lf = ttk.LabelFrame(ctrl_frame, text="Самодиагностика топологии и чексумма", padding=5)
        info_lf.pack(fill=tk.BOTH, expand=True, pady=3)
        self.info_text = tk.Text(info_lf, height=10, width=40, font=("Consolas", 8))
        self.info_text.pack(fill=tk.BOTH, expand=True)

        # Вьюпорты 2x2
        vp_frame = ttk.Frame(self.root)
        vp_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.canvases = {}
        self.photo_refs = {}
        specs = [
            ("oxy", "Ортографическая проекция Oxy", 0, 0),
            ("oxz", "Ортографическая проекция Oxz", 0, 1),
            ("oyz", "Ортографическая проекция Oyz", 1, 0),
            ("persp", "Перспективная проекция + Камера (ЛКМ - облет, Колесо - зум)", 1, 1),
        ]
        for key, title, r, c in specs:
            f = ttk.LabelFrame(vp_frame, text=title, padding=2)
            f.grid(row=r, column=c, sticky=tk.NSEW, padx=3, pady=3)
            vp_frame.rowconfigure(r, weight=1)
            vp_frame.columnconfigure(c, weight=1)
            cv = tk.Canvas(f, width=self.vp_w, height=self.vp_h, bg="#101418", highlightthickness=0)
            cv.pack(fill=tk.BOTH, expand=True)
            self.canvases[key] = cv

        pcv = self.canvases["persp"]
        pcv.bind("<ButtonPress-1>", self._cam_mouse_down)
        pcv.bind("<B1-Motion>", self._cam_mouse_drag)
        pcv.bind("<ButtonRelease-1>", self._cam_mouse_up)
        pcv.bind("<MouseWheel>", self._cam_mouse_wheel)
        pcv.bind("<Button-4>", lambda e: self._cam_zoom(1.1))
        pcv.bind("<Button-5>", lambda e: self._cam_zoom(1/1.1))

    def reset_transforms(self):
        self.tx.set(0.0); self.ty.set(0.0); self.tz.set(0.0)
        self.sx.set(1.0); self.sy.set(1.0); self.sz.set(1.0)
        self.rx.set(0.0); self.ry.set(0.0); self.rz.set(0.0)
        self.axis_angle.set(0.0)
        self.update_all()

    def _cam_mouse_down(self, event):
        self.last_mouse = (event.x, event.y)

    def _cam_mouse_drag(self, event):
        if self.last_mouse is None:
            return
        dx = event.x - self.last_mouse[0]
        dy = event.y - self.last_mouse[1]
        self.last_mouse = (event.x, event.y)
        self.cam_yaw += dx * 0.6
        self.cam_pitch = max(-85.0, min(85.0, self.cam_pitch + dy * 0.6))
        self.update_all()

    def _cam_mouse_up(self, event):
        self.last_mouse = None

    def _cam_mouse_wheel(self, event):
        factor = 1.1 if event.delta > 0 else 1.0 / 1.1
        self._cam_zoom(factor)

    def _cam_zoom(self, factor):
        self.cam_dist = max(80.0, min(1200.0, self.cam_dist / factor))
        self.update_all()

    def regenerate(self):
        try:
            seed = int(self.seed_var.get())
        except Exception:
            seed = 42
        mode = "letter" if self.mode_display.get().startswith("1.") else "gear"
        letter = self.letter_var.get() or "М"
        self.vertices, self.triangles, self.edges, self.params = generate_mesh(seed, mode, letter)
        self.update_all()

    def compute_model_matrix(self):
        p1 = [self.p1x.get(), self.p1y.get(), self.p1z.get()]
        p2 = [self.p2x.get(), self.p2y.get(), self.p2z.get()]
        M_axis = mat_rot_arbitrary_axis(p1, p2, self.axis_angle.get())
        T = mat_translate(self.tx.get(), self.ty.get(), self.tz.get())
        S = mat_scale(self.sx.get(), self.sy.get(), self.sz.get())
        Rx = mat_rot_x(self.rx.get())
        Ry = mat_rot_y(self.ry.get())
        Rz = mat_rot_z(self.rz.get())
        return mat_mul(T, mat_mul(S, mat_mul(Rz, mat_mul(Ry, mat_mul(Rx, M_axis)))))

    def update_all(self):
        self.M = self.compute_model_matrix()

        for r in range(4):
            for c in range(4):
                self.mat_labels[r][c].config(text=f"{self.M[r][c]:8.2f}")

        tv = [mat_vec_mul(self.M, v) for v in self.vertices]

        V = len(self.vertices)
        E = len(self.edges)
        F = len(self.triangles)
        euler = V - E + F
        genus = self.params.get("genus", 0)
        target_euler = 2 - 2 * genus
        euler_ok = "OK" if euler == target_euler else f"Ожидалось {target_euler}"

        cx = sum(v[0] for v in tv) / V
        cy = sum(v[1] for v in tv) / V
        cz = sum(v[2] for v in tv) / V

        det = mat_det3(self.M)
        total_area = 0.0
        for a, b, c in self.triangles:
            va, vb, vc = tv[a], tv[b], tv[c]
            cross = vec_cross(vec_sub(vb, va), vec_sub(vc, va))
            total_area += 0.5 * vec_len(cross)

        p = self.params
        info = (
            f"Объект: {p.get('mode')} ({p.get('letter') if p.get('mode')=='letter' else 'Seed-фланец'})\n"
            f"P={p.get('P')} вершин 2D-контура, Q={p.get('Q')} отв.\n"
            f"H={p.get('H'):.1f}, twist={p.get('alpha_twist'):.1f}°, taper={p.get('k_taper'):.2f}\n"
            f"----------------------------------------\n"
            f"V (вершины) = {V}\n"
            f"E (ребра)   = {E}\n"
            f"F (грани)   = {F}\n"
            f"Эйлер V-E+F = {euler} (g={genus}, норма {target_euler}) [{euler_ok}]\n"
            f"det(M_3x3)  = {det:.4f} ({'отражение' if det < 0 else 'без отражения'})\n"
            f"Центр масс (чексумма):\n  ({cx:.2f}, {cy:.2f}, {cz:.2f})\n"
            f"Площадь поверхности: {total_area:.2f}\n"
        )
        self.info_text.config(state=tk.NORMAL)
        self.info_text.delete("1.0", tk.END)
        self.info_text.insert(tk.END, info)
        self.info_text.config(state=tk.DISABLED)

        self.render_ortho_viewport("oxy", tv)
        self.render_ortho_viewport("oxz", tv)
        self.render_ortho_viewport("oyz", tv)
        self.render_persp_viewport("persp", tv)

    def _make_photo(self, w, h, rgb_bytes):
        if HAS_PIL:
            img = Image.frombytes("RGB", (w, h), bytes(rgb_bytes))
            return ImageTk.PhotoImage(img)
        raw = bytearray()
        stride = w * 3
        for y in range(h):
            raw.append(0)
            raw.extend(rgb_bytes[y*stride:(y+1)*stride])
        compressed = zlib.compress(bytes(raw), level=1)

        def png_chunk(tag, data):
            return (
                struct.pack(">I", len(data)) +
                tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
            )

        ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        png_bytes = (
            b"\x89PNG\r\n\x1a\n" +
            png_chunk(b"IHDR", ihdr) +
            png_chunk(b"IDAT", compressed) +
            png_chunk(b"IEND", b"")
        )
        b64 = base64.b64encode(png_bytes).decode("ascii")
        return tk.PhotoImage(data=b64)

    def render_ortho_viewport(self, key, tv):
        cv = self.canvases[key]
        cv.delete("all")
        W, H_px = self.vp_w, self.vp_h
        rgb = bytearray([16, 20, 24] * (W * H_px))

        if key == "oxy":
            ui, vi, di, ulbl, vlbl = 0, 1, 2, "X", "Y"
        elif key == "oxz":
            ui, vi, di, ulbl, vlbl = 0, 2, 1, "X", "Z"
        else:
            ui, vi, di, ulbl, vlbl = 1, 2, 0, "Y", "Z"

        us = [v[ui] for v in tv]
        vs = [v[vi] for v in tv]
        min_u, max_u = min(us), max(us)
        min_v, max_v = min(vs), max(vs)
        cu = 0.5 * (min_u + max_u)
        cv_ = 0.5 * (min_v + max_v)
        span = max(max_u - min_u, max_v - min_v, 120.0) * 1.35
        scale = min(W, H_px) / span

        def to_screen(u, v):
            px = int(W * 0.5 + (u - cu) * scale)
            py = int(H_px * 0.5 - (v - cv_) * scale)
            return px, py

        step_world = 20.0
        step_px = max(8, int(step_world * scale))
        if step_px >= 8:
            for x in range(W // 2 % step_px, W, step_px):
                for y in range(H_px):
                    idx = (y * W + x) * 3
                    rgb[idx] = min(255, rgb[idx] + 14)
                    rgb[idx+1] = min(255, rgb[idx+1] + 18)
                    rgb[idx+2] = min(255, rgb[idx+2] + 22)
            for y in range(H_px // 2 % step_px, H_px, step_px):
                for x in range(W):
                    idx = (y * W + x) * 3
                    rgb[idx] = min(255, rgb[idx] + 14)
                    rgb[idx+1] = min(255, rgb[idx+1] + 18)
                    rgb[idx+2] = min(255, rgb[idx+2] + 22)

        ox, oy = to_screen(0.0, 0.0)
        if 0 <= oy < H_px:
            for x in range(W):
                idx = (oy * W + x) * 3
                rgb[idx], rgb[idx+1], rgb[idx+2] = 70, 70, 85
        if 0 <= ox < W:
            for y in range(H_px):
                idx = (y * W + ox) * 3
                rgb[idx], rgb[idx+1], rgb[idx+2] = 70, 70, 85

        if self.render_mode_var.get() == "solid" and len(self.triangles) > 0:
            zbuf = [1e18] * (W * H_px)
            light = [self.light_x.get(), self.light_y.get(), self.light_z.get()]
            det = mat_det3(self.M)

            proj = []
            for v in tv:
                px, py = to_screen(v[ui], v[vi])
                proj.append((px, py, v[di]))

            for a, b, c in self.triangles:
                va, vb, vc = tv[a], tv[b], tv[c]
                n = vec_cross(vec_sub(vb, va), vec_sub(vc, va))
                if det < 0:
                    n = [-n[0], -n[1], -n[2]]
                n = vec_norm(n)

                center = [
                    (va[0]+vb[0]+vc[0])/3.0,
                    (va[1]+vb[1]+vc[1])/3.0,
                    (va[2]+vb[2]+vc[2])/3.0
                ]
                L = vec_norm(vec_sub(light, center))
                diff = max(0.0, vec_dot(n, L))
                intensity = 0.28 + 0.72 * diff
                cr = int(min(255, 80 * intensity + 30 * diff))
                cg = int(min(255, 165 * intensity))
                cb = int(min(255, 225 * intensity))

                x0, y0, z0 = proj[a]
                x1, y1, z1 = proj[b]
                x2, y2, z2 = proj[c]

                minx = max(0, min(x0, x1, x2))
                maxx = min(W - 1, max(x0, x1, x2))
                miny = max(0, min(y0, y1, y2))
                maxy = min(H_px - 1, max(y0, y1, y2))

                area = (x1 - x0)*(y2 - y0) - (y1 - y0)*(x2 - x0)
                if abs(area) < 1e-6:
                    continue

                for py in range(miny, maxy + 1):
                    y_curr = py + 0.5
                    for px in range(minx, maxx + 1):
                        x_curr = px + 0.5
                        w0 = ((x1 - x_curr)*(y2 - y_curr) - (y1 - y_curr)*(x2 - x_curr)) / area
                        w1 = ((x2 - x_curr)*(y0 - y_curr) - (y2 - y_curr)*(x0 - x_curr)) / area
                        w2 = 1.0 - w0 - w1
                        if w0 >= 0.0 and w1 >= 0.0 and w2 >= 0.0:
                            z = w0*z0 + w1*z1 + w2*z2
                            depth_val = -z
                            idx_p = py * W + px
                            if depth_val < zbuf[idx_p]:
                                zbuf[idx_p] = depth_val
                                p3 = idx_p * 3
                                rgb[p3], rgb[p3+1], rgb[p3+2] = cr, cg, cb

        photo = self._make_photo(W, H_px, rgb)
        self.photo_refs[key] = photo
        cv.create_image(0, 0, anchor=tk.NW, image=photo)

        if self.render_mode_var.get() == "wireframe":
            proj = [to_screen(v[ui], v[vi]) for v in tv]
            for u, v in self.edges:
                cv.create_line(proj[u][0], proj[u][1], proj[v][0], proj[v][1], fill="#5ce1e6", width=1)

        p1 = [self.p1x.get(), self.p1y.get(), self.p1z.get(), 1.0]
        p2 = [self.p2x.get(), self.p2y.get(), self.p2z.get(), 1.0]
        x1_ax, y1_ax = to_screen(p1[ui], p1[vi])
        x2_ax, y2_ax = to_screen(p2[ui], p2[vi])
        cv.create_line(x1_ax, y1_ax, x2_ax, y2_ax, fill="#ff5252", width=2, dash=(6, 4))
        cv.create_oval(x1_ax-4, y1_ax-4, x1_ax+4, y1_ax+4, outline="#ff5252", width=2)
        cv.create_oval(x2_ax-4, y2_ax-4, x2_ax+4, y2_ax+4, outline="#ff5252", width=2)
        cv.create_text(x1_ax+8, y1_ax-8, text="P1", fill="#ff8a80", font=("Arial", 8, "bold"))
        cv.create_text(x2_ax+8, y2_ax-8, text="P2", fill="#ff8a80", font=("Arial", 8, "bold"))

        cv.create_text(W - 15, oy - 12, text=ulbl, fill="#ffd54f", font=("Arial", 10, "bold"))
        cv.create_text(ox + 12, 15, text=vlbl, fill="#ffd54f", font=("Arial", 10, "bold"))
        cv.create_text(10, H_px - 12, anchor=tk.W, text=f"Сетка: {step_world:.0f} ед. | Масштаб: {scale:.2f} px/ед.",
                       fill="#90a4ae", font=("Consolas", 8))

    def render_persp_viewport(self, key, tv):
        cv = self.canvases[key]
        cv.delete("all")
        W, H_px = self.vp_w, self.vp_h
        rgb = bytearray([16, 20, 24] * (W * H_px))

        yaw_r = math.radians(self.cam_yaw)
        pitch_r = math.radians(self.cam_pitch)
        eye = [
            self.cam_dist * math.cos(pitch_r) * math.sin(yaw_r),
            self.cam_dist * math.sin(pitch_r),
            self.cam_dist * math.cos(pitch_r) * math.cos(yaw_r)
        ]
        target = [0.0, 0.0, 20.0]
        up = [0.0, 1.0, 0.0]

        V_mat = mat_look_at(eye, target, up)
        P_mat = mat_perspective(55.0, W / float(H_px), 5.0, 2500.0)
        PV = mat_mul(P_mat, V_mat)

        def project_point(pt_world):
            clip = mat_vec_mul(PV, pt_world)
            w = clip[3]
            if abs(w) < 1e-6:
                return None
            x_ndc = clip[0] / w
            y_ndc = clip[1] / w
            z_ndc = clip[2] / w
            px = (x_ndc + 1.0) * 0.5 * W
            py = (1.0 - y_ndc) * 0.5 * H_px
            return (px, py, z_ndc, w)

        proj = [project_point(v) for v in tv]

        zbuf = [1e18] * (W * H_px)
        light = [self.light_x.get(), self.light_y.get(), self.light_z.get()]
        det = mat_det3(self.M)

        visible_count = 0
        total_count = len(self.triangles)

        for a, b, c in self.triangles:
            pa, pb, pc = proj[a], proj[b], proj[c]
            if pa is None or pb is None or pc is None:
                continue

            va, vb, vc = tv[a], tv[b], tv[c]
            n = vec_cross(vec_sub(vb, va), vec_sub(vc, va))
            if det < 0:
                n = [-n[0], -n[1], -n[2]]
            n = vec_norm(n)

            center = [
                (va[0] + vb[0] + vc[0]) / 3.0,
                (va[1] + vb[1] + vc[1]) / 3.0,
                (va[2] + vb[2] + vc[2]) / 3.0
            ]
            v_cam = vec_sub(eye, center)
            if vec_dot(n, v_cam) <= 0.0:
                continue

            visible_count += 1

            L = vec_norm(vec_sub(light, center))
            diff = max(0.0, vec_dot(n, L))
            intensity = 0.25 + 0.75 * diff
            cr = int(min(255, 70 * intensity + 40 * diff))
            cg = int(min(255, 175 * intensity))
            cb = int(min(255, 235 * intensity))

            if self.render_mode_var.get() == "wireframe":
                continue

            x0, y0, z0, _ = pa
            x1, y1, z1, _ = pb
            x2, y2, z2, _ = pc

            minx = max(0, int(math.floor(min(x0, x1, x2))))
            maxx = min(W - 1, int(math.ceil(max(x0, x1, x2))))
            miny = max(0, int(math.floor(min(y0, y1, y2))))
            maxy = min(H_px - 1, int(math.ceil(max(y0, y1, y2))))

            area = (x1 - x0)*(y2 - y0) - (y1 - y0)*(x2 - x0)
            if abs(area) < 1e-6:
                continue

            for py in range(miny, maxy + 1):
                yc = py + 0.5
                row_off = py * W
                for px in range(minx, maxx + 1):
                    xc = px + 0.5
                    w0 = ((x1 - xc)*(y2 - yc) - (y1 - yc)*(x2 - xc)) / area
                    if w0 < 0.0:
                        continue
                    w1 = ((x2 - xc)*(y0 - yc) - (y2 - yc)*(x0 - xc)) / area
                    if w1 < 0.0:
                        continue
                    w2 = 1.0 - w0 - w1
                    if w2 < 0.0:
                        continue

                    z_interp = w0 * z0 + w1 * z1 + w2 * z2
                    idx_p = row_off + px
                    if z_interp < zbuf[idx_p]:
                        zbuf[idx_p] = z_interp
                        p3 = idx_p * 3
                        rgb[p3], rgb[p3+1], rgb[p3+2] = cr, cg, cb

        photo = self._make_photo(W, H_px, rgb)
        self.photo_refs[key] = photo
        cv.create_image(0, 0, anchor=tk.NW, image=photo)

        if self.render_mode_var.get() == "wireframe":
            for a, b, c in self.triangles:
                pa, pb, pc = proj[a], proj[b], proj[c]
                if pa and pb and pc:
                    va, vb, vc = tv[a], tv[b], tv[c]
                    n = vec_cross(vec_sub(vb, va), vec_sub(vc, va))
                    if det < 0:
                        n = [-n[0], -n[1], -n[2]]
                    center = [(va[0]+vb[0]+vc[0])/3.0, (va[1]+vb[1]+vc[1])/3.0, (va[2]+vb[2]+vc[2])/3.0]
                    if vec_dot(vec_norm(n), vec_sub(eye, center)) > 0:
                        cv.create_line(pa[0], pa[1], pb[0], pb[1], fill="#5ce1e6", width=1)
                        cv.create_line(pb[0], pb[1], pc[0], pc[1], fill="#5ce1e6", width=1)
                        cv.create_line(pc[0], pc[1], pa[0], pa[1], fill="#5ce1e6", width=1)

        p1_w = [self.p1x.get(), self.p1y.get(), self.p1z.get(), 1.0]
        p2_w = [self.p2x.get(), self.p2y.get(), self.p2z.get(), 1.0]
        pp1 = project_point(p1_w)
        pp2 = project_point(p2_w)
        if pp1 and pp2:
            cv.create_line(pp1[0], pp1[1], pp2[0], pp2[1], fill="#ff5252", width=2, dash=(7, 4))
            cv.create_oval(pp1[0]-4, pp1[1]-4, pp1[0]+4, pp1[1]+4, outline="#ff5252", width=2)
            cv.create_oval(pp2[0]-4, pp2[1]-4, pp2[0]+4, pp2[1]+4, outline="#ff5252", width=2)
            cv.create_text(pp1[0]+8, pp1[1]-8, text="P1", fill="#ff8a80", font=("Arial", 8, "bold"))
            cv.create_text(pp2[0]+8, pp2[1]-8, text="P2", fill="#ff8a80", font=("Arial", 8, "bold"))

        cv.create_text(
            10, H_px - 26, anchor=tk.W,
            text=f"LookAt Eye=({eye[0]:.0f},{eye[1]:.0f},{eye[2]:.0f}) Dist={self.cam_dist:.0f}",
            fill="#b0bec5", font=("Consolas", 8)
        )
        cv.create_text(
            10, H_px - 12, anchor=tk.W,
            text=f"Видимых граней (Back-Face Culling): {visible_count}/{total_count} | Z-buffer+Lambert",
            fill="#90a4ae", font=("Consolas", 8)
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = Lab6App(root)
    root.mainloop()