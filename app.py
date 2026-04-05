import os
os.environ["TK_SILENCE_DEPRECATION"] = "1"
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import yt_dlp
import warnings
import whisper
warnings.filterwarnings("ignore", message="FP16 is not supported on CPU")


class YTAudioDownloader:
    # Modern dark color palette
    BG_DARK = "#1a1a2e"
    BG_CARD = "#16213e"
    BG_INPUT = "#0f3460"
    ACCENT_1 = "#e94560"       # Red-pink accent
    ACCENT_2 = "#533483"       # Purple accent
    ACCENT_3 = "#0f3460"       # Deep blue
    TEXT_PRIMARY = "#ffffff"
    TEXT_SECONDARY = "#a8b2d1"
    TEXT_MUTED = "#6272a4"
    SUCCESS = "#50fa7b"
    WARNING = "#ffb86c"
    ERROR = "#ff5555"
    GRADIENT_START = "#e94560"
    GRADIENT_END = "#533483"

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("YT Audio Downloader")
        self.root.geometry("680x520")
        self.root.resizable(False, False)
        self.root.configure(bg=self.BG_DARK)

        self.download_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "downloads")
        os.makedirs(self.download_dir, exist_ok=True)
        self.format_var = tk.StringVar(value="mp3")
        self.quality_var = tk.StringVar(value="192")
        self.transcribe_var = tk.BooleanVar(value=True)

        self._setup_styles()
        self._build_ui()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("Card.TFrame", background=self.BG_CARD)
        style.configure("Dark.TFrame", background=self.BG_DARK)

        style.configure("Title.TLabel",
                        background=self.BG_DARK,
                        foreground=self.ACCENT_1,
                        font=("Helvetica", 28, "bold"))

        style.configure("Subtitle.TLabel",
                        background=self.BG_DARK,
                        foreground=self.TEXT_SECONDARY,
                        font=("Helvetica", 11))

        style.configure("Card.TLabel",
                        background=self.BG_CARD,
                        foreground=self.TEXT_PRIMARY,
                        font=("Helvetica", 12))

        style.configure("CardMuted.TLabel",
                        background=self.BG_CARD,
                        foreground=self.TEXT_MUTED,
                        font=("Helvetica", 10))

        style.configure("Status.TLabel",
                        background=self.BG_DARK,
                        foreground=self.TEXT_SECONDARY,
                        font=("Helvetica", 11))

        # Radio buttons
        style.configure("Modern.TRadiobutton",
                        background=self.BG_CARD,
                        foreground=self.TEXT_PRIMARY,
                        font=("Helvetica", 11),
                        focuscolor=self.BG_CARD,
                        indicatorcolor=self.ACCENT_1)
        style.map("Modern.TRadiobutton",
                  background=[("active", self.BG_CARD)],
                  foreground=[("active", self.ACCENT_1)],
                  indicatorcolor=[("selected", self.ACCENT_1)])

        # Checkbutton
        style.configure("Modern.TCheckbutton",
                        background=self.BG_CARD,
                        foreground=self.TEXT_PRIMARY,
                        font=("Helvetica", 11),
                        focuscolor=self.BG_CARD,
                        indicatorcolor=self.ACCENT_1)
        style.map("Modern.TCheckbutton",
                  background=[("active", self.BG_CARD)],
                  foreground=[("active", self.ACCENT_1)],
                  indicatorcolor=[("selected", self.ACCENT_1)])

    def _create_gradient_button(self, parent, text, command, width=200, height=50):
        canvas = tk.Canvas(parent, width=width, height=height,
                           bg=self.BG_DARK, highlightthickness=0, cursor="hand2")

        # Draw gradient rectangle
        steps = 50
        for i in range(steps):
            r1, g1, b1 = 233, 69, 96    # #e94560
            r2, g2, b2 = 83, 52, 131     # #533483
            r = int(r1 + (r2 - r1) * i / steps)
            g = int(g1 + (g2 - g1) * i / steps)
            b = int(b1 + (b2 - b1) * i / steps)
            color = f"#{r:02x}{g:02x}{b:02x}"
            x0 = int(width * i / steps)
            x1 = int(width * (i + 1) / steps)
            canvas.create_rectangle(x0, 0, x1, height, fill=color, outline="")

        # Round corners overlay
        corner_r = 12
        for corner in [(0, 0), (width, 0), (0, height), (width, height)]:
            cx, cy = corner
            canvas.create_oval(cx - corner_r, cy - corner_r,
                               cx + corner_r, cy + corner_r,
                               fill=self.BG_DARK, outline="")

        # Glossy highlight
        canvas.create_rectangle(corner_r, 2, width - corner_r, height // 2 - 2,
                                fill="", outline="")

        # Button text
        canvas.create_text(width // 2, height // 2, text=text,
                           font=("Helvetica", 16, "bold"),
                           fill="white")

        canvas.bind("<Button-1>", lambda e: command())

        # Hover effects
        def on_enter(e):
            canvas.configure(cursor="hand2")
            # Brighten
            for i in range(steps):
                r1, g1, b1 = 255, 100, 130
                r2, g2, b2 = 120, 80, 170
                r = int(r1 + (r2 - r1) * i / steps)
                g = int(g1 + (g2 - g1) * i / steps)
                b = int(b1 + (b2 - b1) * i / steps)
                color = f"#{r:02x}{g:02x}{b:02x}"

        def on_leave(e):
            pass

        canvas.bind("<Enter>", on_enter)
        canvas.bind("<Leave>", on_leave)

        return canvas

    def _build_ui(self):
        # ── Title area ──
        title_frame = ttk.Frame(self.root, style="Dark.TFrame")
        title_frame.pack(fill="x", pady=(25, 5))

        # Icon + Title
        ttk.Label(title_frame, text="YT Audio Downloader",
                  style="Title.TLabel").pack()
        ttk.Label(title_frame, text="Download & transcribe YouTube audio in seconds",
                  style="Subtitle.TLabel").pack(pady=(2, 0))

        # ── Main card ──
        card = ttk.Frame(self.root, style="Card.TFrame")
        card.pack(padx=35, pady=15, fill="both")

        # Inner padding frame
        inner = ttk.Frame(card, style="Card.TFrame")
        inner.pack(padx=25, pady=20, fill="both")

        # URL Section
        ttk.Label(inner, text="YouTube URL", style="Card.TLabel").pack(anchor="w")

        url_frame = tk.Frame(inner, bg=self.BG_INPUT, highlightbackground=self.ACCENT_2,
                             highlightthickness=2, highlightcolor=self.ACCENT_1)
        url_frame.pack(fill="x", pady=(6, 14), ipady=2)

        self.url_entry = tk.Entry(url_frame, font=("Helvetica", 13),
                                  bg=self.BG_INPUT, fg=self.TEXT_PRIMARY,
                                  insertbackground=self.ACCENT_1,
                                  relief="flat", bd=8,
                                  highlightthickness=0)
        self.url_entry.pack(fill="x", padx=2, ipady=2)

        # Format & Quality row
        options_frame = ttk.Frame(inner, style="Card.TFrame")
        options_frame.pack(fill="x", pady=(0, 10))

        # Format
        fmt_frame = ttk.Frame(options_frame, style="Card.TFrame")
        fmt_frame.pack(side="left", expand=True, anchor="w")
        ttk.Label(fmt_frame, text="Format", style="Card.TLabel").pack(anchor="w")
        fmt_btns = ttk.Frame(fmt_frame, style="Card.TFrame")
        fmt_btns.pack(anchor="w", pady=(4, 0))
        for fmt in ["mp3", "wav", "m4a"]:
            ttk.Radiobutton(fmt_btns, text=fmt, variable=self.format_var,
                            value=fmt, style="Modern.TRadiobutton").pack(side="left", padx=(0, 12))

        # Quality
        qual_frame = ttk.Frame(options_frame, style="Card.TFrame")
        qual_frame.pack(side="left", expand=True, anchor="w")
        ttk.Label(qual_frame, text="Quality", style="Card.TLabel").pack(anchor="w")
        qual_btns = ttk.Frame(qual_frame, style="Card.TFrame")
        qual_btns.pack(anchor="w", pady=(4, 0))
        for label, val in [("128k", "128"), ("192k", "192"), ("320k", "320")]:
            ttk.Radiobutton(qual_btns, text=label, variable=self.quality_var,
                            value=val, style="Modern.TRadiobutton").pack(side="left", padx=(0, 12))

        # Transcribe checkbox
        ttk.Checkbutton(inner, text="Transcribe audio to text file",
                        variable=self.transcribe_var,
                        style="Modern.TCheckbutton").pack(anchor="w", pady=(4, 10))

        # Save directory
        dir_frame = ttk.Frame(inner, style="Card.TFrame")
        dir_frame.pack(fill="x", pady=(0, 5))
        ttk.Label(dir_frame, text="Save to:", style="Card.TLabel").pack(side="left")

        self.dir_label = ttk.Label(dir_frame, text=self._truncate_path(self.download_dir),
                                   style="CardMuted.TLabel")
        self.dir_label.pack(side="left", padx=(8, 10))

        browse_btn = tk.Button(dir_frame, text="Browse", command=self._pick_dir,
                               font=("Helvetica", 10, "bold"),
                               bg=self.ACCENT_2, fg="white",
                               activebackground=self.ACCENT_1,
                               activeforeground="white",
                               relief="flat", padx=14, pady=3,
                               cursor="hand2")
        browse_btn.pack(side="right")

        # ── Progress bar ──
        progress_frame = ttk.Frame(self.root, style="Dark.TFrame")
        progress_frame.pack(padx=35, fill="x", pady=(0, 2))

        self.progress_canvas = tk.Canvas(progress_frame, height=8,
                                          bg=self.BG_CARD, highlightthickness=0)
        self.progress_canvas.pack(fill="x")

        # Rounded progress background
        self.progress_bg = self.progress_canvas.create_rectangle(
            0, 0, 0, 8, fill=self.BG_CARD, outline="")
        self.progress_bar = self.progress_canvas.create_rectangle(
            0, 0, 0, 8, fill=self.ACCENT_1, outline="")

        # ── Status ──
        self.status = ttk.Label(self.root, text="Ready", style="Status.TLabel")
        self.status.pack(pady=(4, 0))

        # ── Download button ──
        btn_frame = ttk.Frame(self.root, style="Dark.TFrame")
        btn_frame.pack(pady=(10, 20))

        self.download_btn = self._create_gradient_button(
            btn_frame, "Download", self._start_download, width=220, height=50)
        self.download_btn.pack()

    def _truncate_path(self, path, max_len=40):
        if len(path) <= max_len:
            return path
        return "..." + path[-(max_len - 3):]

    def _pick_dir(self):
        path = filedialog.askdirectory(initialdir=self.download_dir)
        if path:
            self.download_dir = path
            self.dir_label.configure(text=self._truncate_path(path))

    def _start_download(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("Missing URL", "Please paste a YouTube URL.")
            return

        # Disable button visually
        self.download_btn.unbind("<Button-1>")
        self._set_progress(0)
        self.status.configure(text="Starting download...", foreground=self.TEXT_PRIMARY)

        thread = threading.Thread(target=self._download, args=(url,), daemon=True)
        thread.start()

    def _set_progress(self, pct):
        self.progress_canvas.update_idletasks()
        width = self.progress_canvas.winfo_width()
        fill_width = int(width * (pct / 100))
        self.progress_canvas.coords(self.progress_bar, 0, 0, fill_width, 8)

        # Gradient color based on progress
        if pct < 50:
            r = int(233 + (83 - 233) * pct / 100)
            g = int(69 + (52 - 69) * pct / 100)
            b = int(96 + (131 - 96) * pct / 100)
        else:
            r = int(233 + (80 - 233) * pct / 100)
            g = int(69 + (250 - 69) * pct / 100)
            b = int(96 + (123 - 96) * pct / 100)
        color = f"#{max(0,min(255,r)):02x}{max(0,min(255,g)):02x}{max(0,min(255,b)):02x}"
        self.progress_canvas.itemconfig(self.progress_bar, fill=color)

    def _download(self, url):
        audio_fmt = self.format_var.get()
        quality = self.quality_var.get()

        def progress_hook(d):
            if d["status"] == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                downloaded = d.get("downloaded_bytes", 0)
                if total > 0:
                    pct = (downloaded / total) * 100
                    self.root.after(0, self._update_progress, pct)
            elif d["status"] == "finished":
                self.root.after(0, self._update_progress, 100)
                self.root.after(0, lambda: self.status.configure(
                    text="Converting...", foreground=self.WARNING))

        opts = {
            "format": "bestaudio/best",
            "outtmpl": os.path.join(self.download_dir, "%(title)s.%(ext)s"),
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": audio_fmt,
                    "preferredquality": quality,
                }
            ],
            "progress_hooks": [progress_hook],
            "quiet": True,
            "no_warnings": True,
        }

        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)

            audio_path = None
            for f in sorted(os.listdir(self.download_dir),
                            key=lambda x: os.path.getmtime(os.path.join(self.download_dir, x)),
                            reverse=True):
                if f.endswith(f".{audio_fmt}"):
                    audio_path = os.path.join(self.download_dir, f)
                    break

            if self.transcribe_var.get() and audio_path:
                self.root.after(0, lambda: self.status.configure(
                    text="Transcribing audio... (first run downloads model)",
                    foreground=self.ACCENT_1))
                model = whisper.load_model("base")
                result = model.transcribe(audio_path, language="en", task="translate")
                txt_path = os.path.splitext(audio_path)[0] + ".txt"
                with open(txt_path, "w", encoding="utf-8") as f:
                    f.write(result["text"])

            self.root.after(0, self._on_success)
        except Exception as e:
            self.root.after(0, self._on_error, str(e))

    def _update_progress(self, pct):
        self._set_progress(pct)
        self.status.configure(text=f"Downloading... {pct:.0f}%", foreground=self.TEXT_PRIMARY)

    def _on_success(self):
        self.status.configure(text="Download complete!", foreground=self.SUCCESS)
        self.download_btn.bind("<Button-1>", lambda e: self._start_download())

    def _on_error(self, msg):
        self.status.configure(text="Error occurred", foreground=self.ERROR)
        self.download_btn.bind("<Button-1>", lambda e: self._start_download())
        messagebox.showerror("Download Error", msg)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = YTAudioDownloader()
    app.run()
