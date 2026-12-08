import io
import tkinter as tk
from PIL import Image, ImageEnhance, ImageOps, ImageSequence, ImageTk
import base64
import json
import math
import subprocess
import webbrowser
from importlib import resources
import threading
from pathlib import Path
from tkinter import messagebox
from pctoolkit.report import generate_report

import customtkinter as ctk

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BG = "#0f1115"
CARD = "#1a1d24"
HOVER = "#262b36"
BORDER = "#2a2f3a"
ACCENT = "#4f8cff"
MUTED = "#8b93a1"


def load_json(name):
    raw = resources.files("pctoolkit").joinpath(name).read_text(encoding="utf-8")
    return json.loads(raw)

W = 540


def load_frames(size, dim=0.4, max_frames=80):
    for fname in ("assets/bg.gif", "assets/bg.png"):
        try:
            data = resources.files("pctoolkit").joinpath(fname).read_bytes()
        except FileNotFoundError:
            continue
        img = Image.open(io.BytesIO(data))
        frames, delays = [], []
        for f in ImageSequence.Iterator(img):
            fr = ImageOps.fit(f.convert("RGB"), size, Image.LANCZOS)
            fr = ImageEnhance.Brightness(fr).enhance(dim)
            frames.append(ImageTk.PhotoImage(fr))
            delays.append(max(f.info.get("duration", 80), 40))
            if len(frames) >= max_frames:
                break
        return frames, delays
    return [], []


def run(tool):
    if tool.get("type") == "url":
        webbrowser.open(tool["command"])
        return
    enc = base64.b64encode(tool["command"].encode("utf-16-le")).decode()
    args = f"-NoExit -ExecutionPolicy Bypass -EncodedCommand {enc}"
    if tool.get("admin"):
        subprocess.Popen(
            ["powershell", "-NoProfile", "-Command",
             f"Start-Process powershell -Verb RunAs -ArgumentList '{args}'"],
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    else:
        subprocess.Popen(["powershell", *args.split()],
                         creationflags=subprocess.CREATE_NEW_CONSOLE)


class Installer(ctk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master, fg_color=BG)
        self.title("Apps esenciales")
        self.geometry("460x620")
        self.transient(master)
        self.after(200, self.focus)

        ctk.CTkLabel(self, text="Apps List",
                     font=ctk.CTkFont(size=24, weight="bold")).pack(pady=(20, 10))

        scroll = ctk.CTkScrollableFrame(self, fg_color=CARD, corner_radius=14)
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        self.items = []
        for a in load_json("apps.json"):
            var = ctk.BooleanVar(value=a.get("default", False))
            ctk.CTkCheckBox(scroll, text=a["name"], variable=var).pack(
                anchor="w", padx=10, pady=5)
            self.items.append((a, var))

        ctk.CTkButton(self, text="Install selected", height=48,
                      corner_radius=12, fg_color=ACCENT,
                      font=ctk.CTkFont(size=15, weight="bold"),
                      command=self.install).pack(fill="x", padx=20, pady=(0, 20))

    def install(self):
        ids = [a["id"] for a, v in self.items if v.get()]
        if not ids:
            return
        cmd = "; ".join(
            f"winget install --id {i} -e --silent "
            "--accept-package-agreements --accept-source-agreements"
            for i in ids
        ) + "; Write-Host 'Instalación terminada' -ForegroundColor Green"
        run({"type": "powershell", "admin": True, "command": cmd})



class App(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=BG)
        self.title("Rodr1gg ToolsKit")
        try:
            s = self._get_window_scaling()
        except Exception:
            s = 1.0
        S = lambda v: int(v * s)

        tools = load_json("tools.json")
        rows = math.ceil(len(tools) / 2)
        h = 150 + rows * 84 + 30
        self.geometry(f"{W}x{h}")
        self.resizable(False, False)

        self.canvas = tk.Canvas(self, width=S(W), height=S(h), bg=BG,
                                highlightthickness=0, bd=0)
        self.canvas.pack()

        self.frames, self.delays = load_frames((S(W), S(h)))
        self.bg_id = None
        self.idx = 0
        if self.frames:
            self.bg_id = self.canvas.create_image(0, 0, image=self.frames[0], anchor="nw")
            self.animate()

        title_font = ("Segoe UI", -S(34), "bold")
        sub_font = ("Segoe UI", -S(14), "bold")
        self.canvas.create_text(S(W / 2) + 2, S(62), text="Rodr1gg ToolsKit",
                                fill="#000000", font=title_font)
        self.canvas.create_text(S(W / 2), S(60), text="Rodr1gg ToolsKit",
                                fill="#ffffff", font=title_font)
        self.canvas.create_text(S(W / 2), S(104), text="",
                                fill=ACCENT, font=sub_font)

        self.buttons = []
        for i, t in enumerate(tools):
            btn = ctk.CTkButton(
                self.canvas, text=t["name"], width=238, height=68,
                corner_radius=12, bg_color=BG,
                fg_color=CARD, hover_color=HOVER,
                border_width=1, border_color=ACCENT,
                font=ctk.CTkFont(size=15, weight="bold"),
                command=lambda t=t: self.open_tool(t),
            )
            self.canvas.create_window(S(24 + (i % 2) * 254), S(150 + (i // 2) * 84),
                                      window=btn, anchor="nw")
            self.buttons.append(btn)

    def set_buttons(self, state):
        for b in self.buttons:
            b.configure(state=state)

    def animate(self):
        self.canvas.itemconfig(self.bg_id, image=self.frames[self.idx])
        delay = self.delays[self.idx]
        self.idx = (self.idx + 1) % len(self.frames)
        self.after(delay, self.animate)

    def open_tool(self, t):
        kind = t.get("type")
        if kind == "installer":
            Installer(self)
        elif kind == "report":
            self.make_report()
        else:
            run(t)

    def make_report(self):
        self.title("Rodr1gg ToolsKit - generando informe...")
        self.set_buttons("disabled")
        result = {}

        def work():
            try:
                result["path"] = generate_report()
            except Exception as e:
                result["error"] = str(e)

        threading.Thread(target=work, daemon=True).start()
        self.after(300, lambda: self.check_report(result))

    def check_report(self, result):
        if not result:
            self.after(300, lambda: self.check_report(result))
            return
        self.title("Rodr1gg ToolsKit")
        self.set_buttons("normal")
        if "error" in result:
            messagebox.showerror("Informe del equipo", result["error"])
        else:
            webbrowser.open(Path(result["path"]).as_uri())


def main():
    App().mainloop()


if __name__ == "__main__":
    main()