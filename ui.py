import base64
import os
import signal
import threading
import tkinter as tk

import cv2

# OP Clicker Pro - UI only (no automation logic). Theme: red/white video-synced.
# default theme, sampled from assets/video.mp4 (red/rose + off-white on near-black)
C = {
    "bg": "#0a0508", "bg2": "#160c12", "panel": "#1c0f16", "panel2": "#2a151f",
    "sidebar": "#100809", "glow": "#d43f69", "glow2": "#faeef9",
    "text": "#faf0f8", "muted": "#b894a6", "line": "#4a2333", "entry": "#2a1520",
}
FONT = "Segoe UI"


def glow_rect(c, x1, y1, x2, y2, r=16, fill=C["panel"], outline=C["glow"], width=1):
    # rounded rect via polygon (good enough for UI preview)
    pts = []
    for cx, cy, a1, a2 in [(x2-r,y2-r,0,90),(x1+r,y2-r,90,180),(x1+r,y1+r,180,270),(x2-r,y1+r,270,360)]:
        for i in range(0, 91, 15):
            import math
            a = math.radians(a1+i)
            pts += [cx + r*math.cos(a), cy - r*math.sin(a)]
    return c.create_polygon(pts, fill=fill, outline=outline, width=width, smooth=True)


class VideoPlayer:
    # decode MP4 with OpenCV, draw PNG frames into a canvas image item (no Pillow needed)
    def __init__(self, canvas, item, path):
        self.canvas = canvas
        self.item = item
        self.cap = cv2.VideoCapture(path)
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 24
        self.after_id = None

    def start(self):
        self._tick()

    def _tick(self):
        w, h = max(self.canvas.winfo_width(), 1), max(self.canvas.winfo_height(), 1)
        ok, frame = self.cap.read()
        if not ok:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self.cap.read()
        if ok:
            fh, fw = frame.shape[:2]
            scale = max(w / fw, h / fh)
            frame = cv2.resize(frame, (int(fw * scale), int(fh * scale)))
            x, y = (frame.shape[1] - w) // 2, (frame.shape[0] - h) // 2
            frame = frame[y:y + h, x:x + w]
            ok, buf = cv2.imencode(".png", frame)
            if ok:
                self.photo = tk.PhotoImage(data=base64.b64encode(buf.tobytes()).decode("ascii"))
                self.canvas.itemconfig(self.item, image=self.photo)
        self.after_id = self.canvas.after(max(1, int(1000 / self.fps)), self._tick)


class App:
    def __init__(self, root):
        self.root = root
        root.title("OP Clicker Pro")
        root.geometry("980x620")
        root.minsize(860, 540)
        root.configure(bg=C["bg"])
        root.overrideredirect(False)  # keep native frame for simplicity/compat

        self.active = tk.StringVar(value="Home")
        self.gif_player = None

        # title bar
        bar = tk.Frame(root, bg=C["sidebar"], height=44)
        bar.pack(fill="x", side="top")
        bar.pack_propagate(False)
        tk.Label(bar, text="  ✦  OP CLICKER PRO", font=(FONT, 11, "bold"),
                 fg=C["glow2"], bg=C["sidebar"]).pack(side="left", padx=10)
        tk.Label(bar, text="premium automation suite", font=(FONT, 9),
                 fg=C["muted"], bg=C["sidebar"]).pack(side="left", padx=6)

        # body
        body = tk.Frame(root, bg=C["bg"])
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        # sidebar
        self.sidebar = tk.Frame(body, bg=C["sidebar"], width=210)
        self.sidebar.grid(row=0, column=0, sticky="nsw")
        self.sidebar.grid_propagate(False)
        self._build_sidebar()

        # content
        self.content = tk.Frame(body, bg=C["bg"])
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        self.pages = {}
        for name in ("Home", "Clicker", "Auto Paste", "Settings", "About"):
            f = tk.Frame(self.content, bg=C["bg"])
            f.grid(row=0, column=0, sticky="nsew")
            self.pages[name] = f
        self._build_home()
        self._build_clicker()
        self._build_autopaste()
        self._build_settings()
        self._build_about()
        self.show_page("Home")

    def _build_sidebar(self):
        tk.Frame(self.sidebar, bg=C["glow"], height=2).pack(fill="x", side="top")
        brand = tk.Frame(self.sidebar, bg=C["sidebar"])
        brand.pack(fill="x", pady=(22, 18), padx=18)
        # small logo mark
        logo = tk.Canvas(brand, width=44, height=44, bg=C["sidebar"], highlightthickness=0)
        logo.pack()
        logo.create_oval(4, 4, 40, 40, outline=C["glow"], width=2)
        logo.create_text(22, 22, text="OP", fill=C["glow2"], font=(FONT, 11, "bold"))
        tk.Label(brand, text="OP Clicker Pro", font=(FONT, 12, "bold"),
                 fg=C["text"], bg=C["sidebar"]).pack(pady=(8, 0))
        tk.Label(brand, text="v1.0", font=(FONT, 8), fg=C["muted"], bg=C["sidebar"]).pack()

        tk.Frame(self.sidebar, bg=C["line"], height=1).pack(fill="x", padx=16, pady=(0, 12))

        self.nav_btns = {}
        items = [
            ("Home", "⌂"), ("Clicker", "🖱"), ("Auto Paste", "⌨"), ("Settings", "⚙"), ("About", "ⓘ"),
        ]
        for name, icon in items:
            b = tk.Button(self.sidebar, text=f"  {icon}    {name}", anchor="w",
                          font=(FONT, 10), bd=0, padx=16, pady=10,
                          bg=C["sidebar"], fg=C["muted"],
                          activebackground=C["panel2"], activeforeground=C["text"],
                          relief="flat", cursor="hand2",
                          command=lambda n=name: self.show_page(n))
            b.pack(fill="x", padx=10, pady=3)
            self.nav_btns[name] = b

        tk.Frame(self.sidebar, bg=C["sidebar"]).pack(fill="both", expand=True)
        tk.Frame(self.sidebar, bg=C["line"], height=1).pack(fill="x", padx=16, pady=8)
        tk.Label(self.sidebar, text="● ready", font=(FONT, 9), fg="#7ee6a0", bg=C["sidebar"]).pack(
            anchor="w", padx=22, pady=(0, 18))

    def show_page(self, name):
        self.active.set(name)
        for n, b in self.nav_btns.items():
            if n == name:
                b.config(bg=C["panel2"], fg=C["text"],
                         highlightthickness=1, highlightbackground=C["glow"])
            else:
                b.config(bg=C["sidebar"], fg=C["muted"], highlightthickness=0)
        self.pages[name].tkraise()

    # ---------- HOME ----------
    def _build_home(self):
        p = self.pages["Home"]
        p.grid_columnconfigure(0, weight=1)
        p.grid_rowconfigure(0, weight=1)

        # video background canvas
        bg = tk.Canvas(p, bg=C["bg"], highlightthickness=0)
        bg.grid(row=0, column=0, sticky="nsew")
        self.home_canvas = bg
        bg.bind("<Configure>", self._draw_home_bg)

        # MP4 background drawn as a canvas image so profile items stay on top
        self.bg_image = bg.create_image(0, 0, anchor="nw")
        video_path = os.path.join(os.path.dirname(__file__), "assets", "video.mp4")
        self.bg_player = VideoPlayer(bg, self.bg_image, video_path)
        self._video_started = False

    def _draw_home_bg(self, event=None):
        c = self.home_canvas
        c.delete("profile")
        w = c.winfo_width()
        h = c.winfo_height()
        c.coords(self.bg_image, 0, 0)
        c.tag_lower(self.bg_image)
        if w > 1 and h > 1:
            x, y = w * 0.5, h * 0.5
            ox, oy = x - 60, y - 95
            # avatar + name drawn right on the canvas: no box covering the video
            t = ("profile",)
            c.create_oval(ox+5, oy+5, ox+115, oy+115, outline=C["glow"], width=3, tags=t)
            c.create_oval(ox+10, oy+10, ox+110, oy+110, fill="#2b1220", outline=C["glow2"], width=1, tags=t)
            c.create_oval(ox+40, oy+28, ox+80, oy+68, fill="#f2d6c9", outline="", tags=t)
            c.create_arc(ox+30, oy+18, ox+90, oy+78, start=20, extent=200, fill="#3a1526", outline="", tags=t)
            c.create_oval(ox+48, oy+48, ox+56, oy+56, fill=C["glow2"], outline="", tags=t)
            c.create_oval(ox+64, oy+48, ox+72, oy+56, fill=C["glow2"], outline="", tags=t)
            c.create_oval(ox+51, oy+50, ox+54, oy+53, fill="#2b1220", outline="", tags=t)
            c.create_oval(ox+67, oy+50, ox+70, oy+53, fill="#2b1220", outline="", tags=t)
            c.create_arc(ox+52, oy+56, ox+68, oy+66, start=200, extent=140, style="arc", outline="#c9a0b5", width=2, tags=t)
            c.create_polygon(ox+42, oy+28, ox+48, oy+12, ox+60, oy+24, ox+72, oy+12, ox+78, oy+28,
                             fill="#ffcc66", outline="#ffe8a3", tags=t)
            c.create_text(x+1, y+51, text="OP User", font=(FONT, 18, "bold"), fill="#000000", tags=t)
            c.create_text(x, y+50, text="OP User", font=(FONT, 18, "bold"), fill=C["text"], tags=t)
            c.tag_raise("profile")
        if not self._video_started and w > 1 and h > 1:
            self._video_started = True
            self.bg_player.start()

    # ---------- CLICKER (UI only) ----------
    def _build_clicker(self):
        p = self.pages["Clicker"]
        p.grid_columnconfigure(0, weight=1)
        p.grid_rowconfigure(1, weight=1)
        header = tk.Frame(p, bg=C["bg"])
        header.grid(row=0, column=0, sticky="ew", padx=28, pady=(24, 10))
        tk.Label(header, text="Auto Clicker", font=(FONT, 20, "bold"), fg=C["text"], bg=C["bg"]).pack(anchor="w")
        tk.Label(header, text="Atur titik klik dan mode. (UI preview — fungsi belum dihubungkan)",
                 font=(FONT, 9), fg=C["muted"], bg=C["bg"]).pack(anchor="w", pady=(4, 0))

        wrap = tk.Frame(p, bg=C["bg"])
        wrap.grid(row=1, column=0, sticky="nsew", padx=28, pady=(0, 24))
        wrap.grid_columnconfigure(0, weight=1)
        wrap.grid_columnconfigure(1, weight=1)
        wrap.grid_rowconfigure(0, weight=1)

        left = tk.Frame(wrap, bg=C["panel"], padx=18, pady=16, highlightthickness=1, highlightbackground=C["line"])
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        right = tk.Frame(wrap, bg=C["panel"], padx=18, pady=16, highlightthickness=1, highlightbackground=C["line"])
        right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        tk.Label(left, text="Titik Klik", font=(FONT, 12, "bold"), fg=C["glow2"], bg=C["panel"]).pack(anchor="w")
        tk.Label(left, text="Daftar posisi klik (drag bubble pada mode aktif)", font=(FONT, 9),
                 fg=C["muted"], bg=C["panel"]).pack(anchor="w", pady=(2, 10))
        self.click_list = tk.Listbox(left, height=10, bg=C["entry"], fg=C["text"], bd=0,
                                     highlightthickness=1, highlightbackground=C["line"],
                                     selectbackground=C["glow"], font=("Consolas", 10))
        self.click_list.pack(fill="both", expand=True)
        for s in ["1.  x=540, y=420", "2.  x=780, y=420", "3.  x=660, y=560"]:
            self.click_list.insert("end", s)
        r = tk.Frame(left, bg=C["panel"])
        r.pack(fill="x", pady=(10, 0))
        self._btn(r, "+ Tambah titik").pack(side="left", padx=(0, 6))
        self._btn(r, "Hapus", ghost=True).pack(side="left", padx=6)
        self._btn(r, "Kosongkan", ghost=True).pack(side="left", padx=6)

        tk.Label(right, text="Pengaturan", font=(FONT, 12, "bold"), fg=C["glow2"], bg=C["panel"]).pack(anchor="w")
        tk.Label(right, text="Mode klik", font=(FONT, 9, "bold"), fg=C["text"], bg=C["panel"]).pack(anchor="w", pady=(12, 4))
        self._mode = tk.StringVar(value="bergantian")
        for txt, val in [("Bergantian (satu per satu)", "bergantian"), ("Bersamaan", "bersamaan")]:
            tk.Radiobutton(right, text=txt, variable=self._mode, value=val, bg=C["panel"], fg=C["text"],
                           selectcolor=C["entry"], activebackground=C["panel"], activeforeground=C["text"]).pack(anchor="w")
        tk.Label(right, text="Cara klik", font=(FONT, 9, "bold"), fg=C["text"], bg=C["panel"]).pack(anchor="w", pady=(12, 4))
        self._cmode = tk.StringVar(value="move")
        for txt, val in [("Gerak kursor (cocok untuk game)", "move"), ("Tanpa gerak kursor (app biasa)", "nomove")]:
            tk.Radiobutton(right, text=txt, variable=self._cmode, value=val, bg=C["panel"], fg=C["text"],
                           selectcolor=C["entry"], activebackground=C["panel"], activeforeground=C["text"]).pack(anchor="w")

        frm = tk.Frame(right, bg=C["panel"])
        frm.pack(fill="x", pady=(14, 0))
        tk.Label(frm, text="Interval (ms)", font=(FONT, 9), fg=C["muted"], bg=C["panel"]).grid(row=0, column=0, sticky="w")
        tk.Label(frm, text="Delay mulai (dtk)", font=(FONT, 9), fg=C["muted"], bg=C["panel"]).grid(row=0, column=1, sticky="w", padx=(16,0))
        e1 = tk.Entry(frm, bg=C["entry"], fg=C["text"], insertbackground=C["text"], bd=0, width=12,
                      highlightthickness=1, highlightbackground=C["line"]); e1.insert(0, "100")
        e1.grid(row=1, column=0, sticky="w", pady=(4,0))
        e2 = tk.Entry(frm, bg=C["entry"], fg=C["text"], insertbackground=C["text"], bd=0, width=12,
                      highlightthickness=1, highlightbackground=C["line"]); e2.insert(0, "3")
        e2.grid(row=1, column=1, sticky="w", padx=(16,0), pady=(4,0))

        act = tk.Frame(right, bg=C["panel"])
        act.pack(fill="x", pady=(22, 0))
        self._btn(act, "▶  Mulai (F6)", accent=True).pack(side="left", padx=(0, 8))
        self._btn(act, "■  Stop (F6)", danger=True).pack(side="left")
        tk.Label(right, text="Hotkey global: F6  •  UI preview only", font=(FONT, 8),
                 fg=C["muted"], bg=C["panel"]).pack(anchor="w", pady=(14, 0))

    # ---------- AUTO PASTE (UI only) ----------
    def _build_autopaste(self):
        p = self.pages["Auto Paste"]
        p.grid_columnconfigure(0, weight=1)
        header = tk.Frame(p, bg=C["bg"])
        header.grid(row=0, column=0, sticky="ew", padx=28, pady=(24, 10))
        tk.Label(header, text="Auto Paste", font=(FONT, 20, "bold"), fg=C["text"], bg=C["bg"]).pack(anchor="w")
        tk.Label(header, text="Otomatis kirim Ctrl+V lalu Enter dengan jeda waktu. (UI preview — fungsi belum dihubungkan)",
                 font=(FONT, 9), fg=C["muted"], bg=C["bg"]).pack(anchor="w", pady=(4, 0))

        card = tk.Frame(p, bg=C["panel"], padx=24, pady=22, highlightthickness=1, highlightbackground=C["line"])
        card.grid(row=1, column=0, sticky="nw", padx=28, pady=10)

        tk.Label(card, text="Pengaturan Auto Paste", font=(FONT, 12, "bold"), fg=C["glow2"], bg=C["panel"]).grid(row=0, column=0, columnspan=2, sticky="w")
        tk.Label(card, text="Jeda tiap kirim (detik)", font=(FONT, 10), fg=C["text"], bg=C["panel"]).grid(row=1, column=0, sticky="w", pady=(18, 4))
        sec = tk.Entry(card, bg=C["entry"], fg=C["text"], insertbackground=C["text"], bd=0, width=14,
                       highlightthickness=1, highlightbackground=C["glow"], font=(FONT, 11))
        sec.insert(0, "65")
        sec.grid(row=2, column=0, sticky="w")
        tk.Label(card, text="Contoh: 65 = paste + enter setiap 65 detik", font=(FONT, 8), fg=C["muted"], bg=C["panel"]).grid(row=3, column=0, sticky="w", pady=(4,0))

        tk.Label(card, text="Urutan aksi", font=(FONT, 10), fg=C["text"], bg=C["panel"]).grid(row=1, column=1, sticky="w", padx=(40,0), pady=(18,4))
        tk.Label(card, text="1. Ctrl + V  (paste)\n2. Enter      (kirim)\n3. Tunggu N detik, ulangi",
                 font=(FONT, 10), fg=C["muted"], bg=C["panel"], justify="left").grid(row=2, column=1, rowspan=2, sticky="nw", padx=(40,0))

        tk.Frame(card, bg=C["line"], height=1).grid(row=4, column=0, columnspan=2, sticky="ew", pady=18)
        act = tk.Frame(card, bg=C["panel"])
        act.grid(row=5, column=0, columnspan=2, sticky="w")
        self._btn(act, "▶  Mulai", accent=True).pack(side="left", padx=(0, 8))
        self._btn(act, "■  Stop", danger=True).pack(side="left")
        tk.Label(card, text="Tips: mulai punya delay 3 detik agar sempat pindah jendela. (UI preview only)",
                 font=(FONT, 8), fg=C["muted"], bg=C["panel"]).grid(row=6, column=0, columnspan=2, sticky="w", pady=(14,0))

    # ---------- SETTINGS ----------
    def _build_settings(self):
        p = self.pages["Settings"]
        header = tk.Frame(p, bg=C["bg"])
        header.pack(fill="x", padx=28, pady=(24, 10))
        tk.Label(header, text="Settings", font=(FONT, 20, "bold"), fg=C["text"], bg=C["bg"]).pack(anchor="w")
        tk.Label(header, text="Pengaturan tampilan & perilaku.", font=(FONT, 9), fg=C["muted"], bg=C["bg"]).pack(anchor="w", pady=(4,0))

        card = tk.Frame(p, bg=C["panel"], padx=24, pady=20, highlightthickness=1, highlightbackground=C["line"])
        card.pack(fill="x", padx=28, pady=10)
        self._setting_row(card, "Always on top", "Jaga jendela tetap di atas.", True)
        self._setting_row(card, "Tampilkan video background", "Video tema di Home.", True)
        self._setting_row(card, "Konfirmasi sebelum stop", "Tanya dulu sebelum menghentikan.", False)
        tk.Frame(card, bg=C["line"], height=1).pack(fill="x", pady=12)
        tk.Label(card, text="Hotkey", font=(FONT, 10, "bold"), fg=C["text"], bg=C["panel"]).pack(anchor="w")
        tk.Label(card, text="Start/Stop clicker:  F6  (global)", font=(FONT, 9), fg=C["muted"], bg=C["panel"]).pack(anchor="w", pady=(4,0))

    def _setting_row(self, parent, title, desc, default):
        row = tk.Frame(parent, bg=C["panel"])
        row.pack(fill="x", pady=8)
        left = tk.Frame(row, bg=C["panel"])
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text=title, font=(FONT, 10, "bold"), fg=C["text"], bg=C["panel"]).pack(anchor="w")
        tk.Label(left, text=desc, font=(FONT, 8), fg=C["muted"], bg=C["panel"]).pack(anchor="w")
        var = tk.BooleanVar(value=default)
        tk.Checkbutton(row, variable=var, bg=C["panel"], activebackground=C["panel"],
                       selectcolor=C["entry"], fg=C["glow2"]).pack(side="right")

    # ---------- ABOUT ----------
    def _build_about(self):
        p = self.pages["About"]
        p.grid_columnconfigure(0, weight=1)
        p.grid_rowconfigure(0, weight=1)
        center = tk.Frame(p, bg=C["bg"])
        center.grid(row=0, column=0)
        card = tk.Frame(center, bg=C["panel"], padx=40, pady=30, highlightthickness=1, highlightbackground=C["glow"])
        card.pack()
        logo = tk.Canvas(card, width=72, height=72, bg=C["panel"], highlightthickness=0)
        logo.pack(pady=(0, 10))
        logo.create_oval(4, 4, 68, 68, outline=C["glow"], width=2, fill=C["entry"])
        logo.create_text(36, 36, text="OP", fill=C["glow2"], font=(FONT, 18, "bold"))
        tk.Label(card, text="OP Clicker Pro", font=(FONT, 22, "bold"), fg=C["text"], bg=C["panel"]).pack()
        tk.Label(card, text="Version 1.0  •  Desktop Automation Suite", font=(FONT, 9), fg=C["glow2"], bg=C["panel"]).pack(pady=(4, 12))
        tk.Frame(card, bg=C["glow"], height=2, width=220).pack(pady=6)
        tk.Label(card, text="Auto clicker & auto paste dengan tampilan\n"
                            "tema merah-putih yang bersih dan modern.\n\n"
                            "Dibuat dengan Python + Tkinter.",
                 font=(FONT, 10), fg=C["muted"], bg=C["panel"], justify="center").pack(pady=(10, 4))
        tk.Label(card, text="© 2026 OP Clicker Pro", font=(FONT, 8), fg=C["muted"], bg=C["panel"]).pack(pady=(12, 0))

    # ---------- helpers ----------
    def _btn(self, parent, text, accent=False, danger=False, ghost=False):
        if accent:
            bg, fg, ab = C["glow"], "#ffffff", "#b83359"
        elif danger:
            bg, fg, ab = "#3a1824", "#ff8fb1", "#4a2030"
        elif ghost:
            bg, fg, ab = C["panel2"], C["text"], "#3a1a28"
        else:
            bg, fg, ab = C["panel2"], C["text"], "#3a1a28"
        return tk.Button(parent, text=text, bg=bg, fg=fg, activebackground=ab, activeforeground=fg,
                         bd=0, padx=14, pady=7, font=(FONT, 9, "bold"), cursor="hand2",
                         highlightthickness=1, highlightbackground=C["glow"] if accent else C["line"])


if __name__ == "__main__":
    root = tk.Tk()
    stop = threading.Event()
    signal.signal(signal.SIGINT, lambda *_: stop.set())

    def check_stop():
        if stop.is_set():
            root.destroy()
        else:
            root.after(100, check_stop)

    check_stop()
    App(root)
    root.mainloop()
