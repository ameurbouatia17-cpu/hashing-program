import hashlib
import random
import tkinter as tk
from tkinter import filedialog

ALGOS = {
    "MD5": "md5", "SHA-1": "sha1", "SHA-256": "sha256", "SHA-384": "sha384",
    "SHA-512": "sha512", "SHA3-256": "sha3_256", "BLAKE2b": "blake2b",
}
WEAK = {"MD5", "SHA-1"}

BG, CARD, FIELD = "#071a2b", "#0d2a44", "#051423"
TEXT, MUTED = "#e6f4ff", "#8fb3cc"
BLUE, GREEN, RED = "#2563eb", "#10b981", "#f87171"


class HashApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Hash Tool")
        self.geometry("720x720")
        self.minsize(600, 640)
        self.configure(bg=BG)

        self.algo = "SHA-256"
        self.file_path = None
        self.prev_digest = None
        self.hex = ""
        self.anim_job = None
        self.glow = 0

        self.build()
        self.compute()
        self.pulse()

    # ---------------- UI ----------------
    def card(self, title):
        f = tk.Frame(self, bg=CARD, highlightbackground="#12446b", highlightthickness=1)
        f.pack(fill="x", padx=16, pady=7)
        tk.Label(f, text=title, bg=CARD, fg=TEXT,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        return f

    def button(self, parent, text, cmd, primary=False):
        b = tk.Button(parent, text=text, command=cmd, relief="flat", bd=0, cursor="hand2",
                      bg=BLUE if primary else FIELD, fg="white" if primary else TEXT,
                      activebackground=GREEN, activeforeground="white",
                      font=("Segoe UI", 10), padx=12, pady=6)
        b.bind("<Enter>", lambda e: b.config(bg=GREEN))
        b.bind("<Leave>", lambda e: b.config(bg=BLUE if primary else FIELD))
        return b

    def build(self):
        head = tk.Frame(self, bg=BG)
        head.pack(pady=(16, 4))
        self.logo = tk.Label(head, text=" # ", bg=BLUE, fg="white",
                             font=("Segoe UI", 22, "bold"))
        self.logo.pack()
        tk.Label(head, text="Hash Tool", bg=BG, fg=TEXT,
                 font=("Segoe UI", 20, "bold")).pack(pady=(6, 0))
        tk.Label(head, text="Compute the fingerprint of any text or file",
                 bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack()

        # --- input ---
        c1 = self.card("Input text")
        self.input = tk.Text(c1, height=5, wrap="word", bg=FIELD, fg=TEXT,
                             insertbackground=TEXT, relief="flat", bd=0,
                             font=("Segoe UI", 11), padx=8, pady=8)
        self.input.pack(fill="x", padx=12)
        self.input.insert("1.0", "The dragon sleeps beneath the Moonlit Mountain.")
        self.input.bind("<KeyRelease>", self.on_text)

        row = tk.Frame(c1, bg=CARD)
        row.pack(fill="x", padx=12, pady=8)
        self.button(row, "📁 Choose file", self.choose_file).pack(side="left")
        self.fname = tk.Label(row, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 9))
        self.fname.pack(side="left", padx=8)

        algos = tk.Frame(c1, bg=CARD)
        algos.pack(fill="x", padx=12, pady=(0, 12))
        self.algo_buttons = {}
        for name in ALGOS:
            b = tk.Button(algos, text=name, relief="flat", bd=0, cursor="hand2",
                          font=("Segoe UI", 9), padx=9, pady=5,
                          command=lambda n=name: self.set_algo(n))
            b.pack(side="left", padx=(0, 5), pady=2)
            self.algo_buttons[name] = b
        self.refresh_tabs()

        # --- output ---
        c2 = self.card("Hash (fingerprint)")
        self.out = tk.Label(c2, text="", bg=FIELD, fg=GREEN, justify="left", anchor="w",
                            wraplength=640, font=("Consolas", 11), padx=10, pady=12)
        self.out.pack(fill="x", padx=12)
        row2 = tk.Frame(c2, bg=CARD)
        row2.pack(fill="x", padx=12, pady=8)
        self.info = tk.Label(row2, text="", bg=CARD, fg=MUTED, font=("Segoe UI", 9))
        self.info.pack(side="left")
        self.copy_btn = self.button(row2, "📋 Copy", self.copy)
        self.copy_btn.pack(side="right")
        self.warn = tk.Label(c2, text="", bg=CARD, fg="#fbbf24", font=("Segoe UI", 9))
        self.warn.pack(anchor="w", padx=12, pady=(0, 8))

        # --- avalanche ---
        c3 = self.card("Avalanche effect")
        self.bar = tk.Canvas(c3, height=14, bg=FIELD, highlightthickness=0)
        self.bar.pack(fill="x", padx=12)
        self.bar_fill = self.bar.create_rectangle(0, 0, 0, 14, fill=GREEN, width=0)
        self.av_text = tk.Label(
            c3, bg=CARD, fg=MUTED, font=("Segoe UI", 9), anchor="w",
            text="Change one character and watch how many bits flip (expected ≈ 50%).")
        self.av_text.pack(fill="x", padx=12, pady=(6, 10))

        # --- verify ---
        c4 = self.card("Verify a hash")
        self.verify_var = tk.StringVar()
        self.verify_var.trace_add("write", lambda *a: self.verify())
        tk.Entry(c4, textvariable=self.verify_var, bg=FIELD, fg=TEXT, insertbackground=TEXT,
                 relief="flat", font=("Consolas", 10)).pack(fill="x", padx=12, ipady=6)
        self.vstat = tk.Label(c4, text="", bg=CARD, font=("Segoe UI", 10, "bold"))
        self.vstat.pack(anchor="w", padx=12, pady=(6, 10))

    # ---------------- logic ----------------
    def refresh_tabs(self):
        for name, b in self.algo_buttons.items():
            on = name == self.algo
            b.config(bg=GREEN if on else FIELD, fg="white" if on else TEXT,
                     activebackground=BLUE, activeforeground="white")

    def set_algo(self, name):
        self.algo = name
        self.prev_digest = None
        self.refresh_tabs()
        self.compute()

    def choose_file(self):
        path = filedialog.askopenfilename()
        if path:
            self.file_path = path
            self.fname.config(text="📄 " + path.split("/")[-1].split("\\")[-1])
            self.prev_digest = None
            self.compute()

    def on_text(self, _event=None):
        self.file_path = None
        self.fname.config(text="")
        self.compute()

    def compute(self):
        h = hashlib.new(ALGOS[self.algo])
        size = 0
        if self.file_path:
            try:
                with open(self.file_path, "rb") as f:
                    for chunk in iter(lambda: f.read(1 << 20), b""):
                        h.update(chunk)
                        size += len(chunk)
            except OSError as e:
                self.out.config(text=f"Cannot read file: {e}")
                return
        else:
            data = self.input.get("1.0", "end-1c").encode("utf-8")
            h.update(data)
            size = len(data)

        digest = h.digest()
        self.hex = digest.hex()
        self.info.config(text=f"{self.algo} · {len(digest) * 8} bits · {size} bytes")
        self.warn.config(text="⚠ Weak algorithm: do not use for security."
                         if self.algo in WEAK else "")
        self.animate(self.hex)
        self.avalanche(digest)
        self.verify()

    def animate(self, target, frame=0, total=22):
        if self.anim_job:
            self.after_cancel(self.anim_job)
        k = len(target) * frame // total
        junk = "".join(random.choice("0123456789abcdef") for _ in range(len(target) - k))
        self.out.config(text=target[:k] + junk)
        if frame < total:
            self.anim_job = self.after(18, self.animate, target, frame + 1, total)
        else:
            self.out.config(text=target)

    def avalanche(self, digest):
        if self.prev_digest and len(self.prev_digest) == len(digest):
            diff = bin(int.from_bytes(digest, "big") ^
                       int.from_bytes(self.prev_digest, "big")).count("1")
            pct = diff / (len(digest) * 8) * 100
            self.update_idletasks()
            self.bar.coords(self.bar_fill, 0, 0, self.bar.winfo_width() * pct / 100, 14)
            self.av_text.config(
                text=f"{pct:.1f}% of the bits changed vs the previous hash (expected ≈ 50%).")
        self.prev_digest = digest

    def verify(self):
        v = self.verify_var.get().strip().lower()
        if not v:
            self.vstat.config(text="")
        elif v == self.hex:
            self.vstat.config(text="✔ Hashes match", fg=GREEN)
        else:
            self.vstat.config(text="✖ Hashes do not match", fg=RED)

    def copy(self):
        self.clipboard_clear()
        self.clipboard_append(self.hex)
        self.copy_btn.config(text="✔ Copied")
        self.after(1400, lambda: self.copy_btn.config(text="📋 Copy"))

    def pulse(self):
        """Gentle blue <-> green pulse on the logo."""
        self.glow = (self.glow + 1) % 60
        t = abs(30 - self.glow) / 30
        a, b = (0x25, 0x63, 0xEB), (0x10, 0xB9, 0x81)
        c = "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
        self.logo.config(bg=c)
        self.after(60, self.pulse)


if __name__ == "__main__":
    HashApp().mainloop()