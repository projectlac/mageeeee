import json
import os
import threading
import time
import tkinter as tk
import customtkinter as ctk

import config
from bot_engine import AdvancedMapTracker, DodgeManager, MageComboState, force_unstuck_step, random_step, scan_monster_hp, scan_priority_loot_direct

# Cau hinh giao dien Dark Mode chuan CustomTkinter
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

CONFIG_FILE = "user_config.json"


class ScreenSnipper(ctk.CTkToplevel):
    """Cua so lop phu trong suot cho phep keo tha chon vung quet man hinh."""
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        self.start_x = None
        self.start_y = None
        self.rect_id = None

        # Cau hinh phu toan man hinh, trong suot nhe
        self.attributes('-fullscreen', True)
        self.attributes('-alpha', 0.3)
        self.attributes('-topmost', True)
        self.config(cursor="cross")

        self.canvas = tk.Canvas(self, cursor="cross", bg="gray")
        self.canvas.pack(fill="both", expand=True)

        # Bat su kien chuot
        self.canvas.bind("<ButtonPress-1>", self.on_button_press)
        self.canvas.bind("<B1-Motion>", self.on_move_press)
        self.canvas.bind("<ButtonRelease-1>", self.on_button_release)
        self.bind("<Escape>", lambda e: self.destroy_and_restore())

    def on_button_press(self, event):
        self.start_x = event.x
        self.start_y = event.y
        self.rect_id = self.canvas.create_rectangle(
            self.start_x, self.start_y, 1, 1, outline='red', width=2
        )

    def on_move_press(self, event):
        cur_x, cur_y = (event.x, event.y)
        self.canvas.coords(self.rect_id, self.start_x, self.start_y, cur_x, cur_y)

    def on_button_release(self, event):
        end_x, end_y = (event.x, event.y)

        left = min(self.start_x, end_x)
        top = min(self.start_y, end_y)
        width = abs(end_x - self.start_x)
        height = abs(end_y - self.start_y)

        if width > 10 and height > 10:
            self.callback((left, top, width, height))
        else:
            self.callback(None)

        self.destroy()

    def destroy_and_restore(self):
        self.callback(None)
        self.destroy()


class SkillRow(ctk.CTkFrame):
    """Dong nhap 1 ky nang: phim, loai (thuong/niem), thoi gian."""
    def __init__(self, parent, on_remove=None):
        super().__init__(parent, fg_color="transparent")
        self.on_remove = on_remove

        self.chk_channel = ctk.CTkCheckBox(
            self,
            text="Niem",
            width=80,
            command=self._on_toggle
        )
        self.chk_channel.pack(side="left", padx=(5, 10))

        self.entry_key = ctk.CTkEntry(self, width=80, placeholder_text="Phim")
        self.entry_key.pack(side="left", padx=(0, 10))

        self.lbl_time = ctk.CTkLabel(self, text="Delay", width=80)
        self.lbl_time.pack(side="left")

        self.entry_time = ctk.CTkEntry(self, width=100)
        self.entry_time.pack(side="left", padx=(0, 10))

        self.btn_remove = ctk.CTkButton(
            self,
            text="X",
            width=35,
            fg_color="darkred",
            hover_color="red",
            command=self._on_remove
        )
        self.btn_remove.pack(side="left", padx=(5, 0))

    def _on_toggle(self):
        is_channel = self.chk_channel.get()
        self.lbl_time.configure(text="Giu" if is_channel else "Delay")

    def _on_remove(self):
        if self.on_remove:
            self.on_remove(self)

    def get_data(self):
        key = self.entry_key.get().strip()
        if not key:
            return None, "Thieu phim ky nang"
        raw_time = self.entry_time.get().strip()
        if not raw_time:
            return None, f"Ky nang '{key}' thieu thoi gian"
        try:
            t = float(raw_time)
            if t <= 0:
                return None, f"Ky nang '{key}' thoi gian phai lon hon 0"
        except ValueError:
            return None, f"Ky nang '{key}' thoi gian khong hop le"

        if self.chk_channel.get():
            return {
                "name": f"Channel {key.upper()}",
                "key": key,
                "type": "channel",
                "hold_time": t,
                "cast_delay": 0.0
            }, None
        else:
            return {
                "name": f"Skill {key.upper()}",
                "key": key,
                "type": "normal",
                "cast_delay": t
            }, None

    def set_data(self, skill):
        self.entry_key.delete(0, "end")
        self.entry_key.insert(0, skill.get("key", ""))

        self.entry_time.delete(0, "end")
        if skill.get("type") == "channel":
            self.chk_channel.select()
            self.entry_time.insert(0, str(skill.get("hold_time", "")))
        else:
            self.chk_channel.deselect()
            self.entry_time.insert(0, str(skill.get("cast_delay", "")))
        self._on_toggle()


class BotGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Mage Game Bot - Control Panel")
        self.geometry("1100x900")
        self.minsize(950, 750)
        self.resizable(True, True)

        # Layout 4 khu vuc: config | buttons
        #                       skills
        #                       logs
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)  # top
        self.grid_rowconfigure(1, weight=1)  # skills
        self.grid_rowconfigure(2, weight=2, minsize=180)  # logs luon ro rang

        self.bot_running = False
        self.bot_thread = None

        # ==========================================
        # ZONE 1 + 4: CONFIG (trai) & BUTTONS (phai)
        # ==========================================
        self.frame_top = ctk.CTkFrame(self)
        self.frame_top.grid(row=0, column=0, sticky="nsew", padx=15, pady=(15, 5))
        self.frame_top.grid_columnconfigure(0, weight=3)
        self.frame_top.grid_columnconfigure(1, weight=1)
        self.frame_top.grid_rowconfigure(0, weight=1)

        # --- Zone 1: Cau hinh ---
        self.frame_config = ctk.CTkFrame(self.frame_top)
        self.frame_config.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        self.frame_config_left = ctk.CTkFrame(self.frame_config, fg_color="transparent")
        self.frame_config_left.pack(side="left", fill="both", expand=True, padx=10, pady=5)

        self.frame_config_right = ctk.CTkFrame(self.frame_config, fg_color="transparent")
        self.frame_config_right.pack(side="left", fill="both", expand=True, padx=10, pady=5)

        # === COT TRAI ===
        # O 1: Vung Quet Man Hinh + Nut Keo Tha Snipping
        self.lbl_region = ctk.CTkLabel(
            self.frame_config_left,
            text="Vung quet man hinh (Left, Top, Width, Height):"
        )
        self.lbl_region.pack(anchor="w", pady=(5, 0))

        self.frame_region_input = ctk.CTkFrame(self.frame_config_left, fg_color="transparent")
        self.frame_region_input.pack(fill="x", pady=(0, 5))

        self.entry_region = ctk.CTkEntry(self.frame_region_input)
        default_region = getattr(config, 'GAME_REGION', (0, 0, 1920, 1080))
        region_str = f"{default_region[0]}, {default_region[1]}, {default_region[2]}, {default_region[3]}" if default_region else "0, 0, 1920, 1080"
        self.entry_region.insert(0, region_str)
        self.entry_region.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.btn_snip = ctk.CTkButton(
            self.frame_region_input,
            text="[Snip] Game",
            width=130,
            command=self._snip_game_region
        )
        self.btn_snip.pack(side="left")

        # O 2: Ma Hex mau thanh mau Quai
        self.lbl_hp_color = ctk.CTkLabel(
            self.frame_config_left,
            text="Ma Hex mau thanh mau Quai (Vi du: #ff0000):"
        )
        self.lbl_hp_color.pack(anchor="w", pady=(0, 0))

        self.entry_hp_color = ctk.CTkEntry(self.frame_config_left)
        self.entry_hp_color.insert(0, getattr(config, 'HP_HEX_COLOR', "#ff0000"))
        self.entry_hp_color.pack(fill="x", pady=(0, 5))

        # O 3: Thu tu ma Hex uu tien nhat do
        self.lbl_loot_priority = ctk.CTkLabel(
            self.frame_config_left,
            text="Thu tu ma Hex uu tien nhat (Dung dau '>'):"
        )
        self.lbl_loot_priority.pack(anchor="w", pady=(0, 0))

        default_loot_str = getattr(config, 'LOOT_COLOR_PRIORITY_STR', "#ff0000 > #ffd700 > #00ff00 > #aaaaaa")
        self.entry_loot_priority = ctk.CTkEntry(self.frame_config_left)
        self.entry_loot_priority.insert(0, default_loot_str)
        self.entry_loot_priority.pack(fill="x", pady=(0, 5))

        # === COT PHAI ===
        # O 4: Currency Text
        self.lbl_currencies = ctk.CTkLabel(
            self.frame_config_right,
            text="Priority Currencies Text (Phan cach bang dau phay):"
        )
        self.lbl_currencies.pack(anchor="w", pady=(5, 0))

        default_currencies = ", ".join(getattr(config, 'PRIORITY_CURRENCIES', ["divine orb", "exalted orb"]))
        self.entry_currencies = ctk.CTkEntry(self.frame_config_right)
        self.entry_currencies.insert(0, default_currencies)
        self.entry_currencies.pack(fill="x", pady=(0, 5))

        # O 5: Vung trang thai map (HUD top-right, de doc "Map Complete")
        self.lbl_map_status = ctk.CTkLabel(
            self.frame_config_right,
            text="Vung trang thai map (Left, Top, Width, Height):"
        )
        self.lbl_map_status.pack(anchor="w", pady=(0, 0))

        self.frame_map_status_input = ctk.CTkFrame(self.frame_config_right, fg_color="transparent")
        self.frame_map_status_input.pack(fill="x", pady=(0, 5))

        self.entry_map_status = ctk.CTkEntry(self.frame_map_status_input)
        default_map_status = getattr(config, 'MAP_STATUS_REGION', "")
        self.entry_map_status.insert(0, ", ".join(str(x) for x in default_map_status) if default_map_status else "")
        self.entry_map_status.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.btn_snip_map_status = ctk.CTkButton(
            self.frame_map_status_input,
            text="[Snip] HUD",
            width=130,
            command=self._snip_map_status
        )
        self.btn_snip_map_status.pack(side="left")

        # O 6: So buoc idle truoc khi thoat map
        self.lbl_idle = ctk.CTkLabel(
            self.frame_config_right,
            text="So buoc khong thay quai/loot de thoat map:"
        )
        self.lbl_idle.pack(anchor="w", pady=(0, 0))

        self.entry_idle = ctk.CTkEntry(self.frame_config_right)
        self.entry_idle.insert(0, str(getattr(config, 'MAX_IDLE_SEARCH', 30)))
        self.entry_idle.pack(fill="x", pady=(0, 5))

        # O 6.5: Chon content can clear
        self.lbl_content = ctk.CTkLabel(
            self.frame_config_right,
            text="Content can clear (icon muc tieu):"
        )
        self.lbl_content.pack(anchor="w", pady=(0, 0))

        self.frame_content = ctk.CTkFrame(self.frame_config_right, fg_color="transparent")
        self.frame_content.pack(fill="x", pady=(0, 5))

        self.content_checkboxes = {}
        for name in self._get_content_icons():
            var = tk.BooleanVar(value=(name in getattr(config, "MAP_CONTENT_TARGETS", [])))
            cb = ctk.CTkCheckBox(self.frame_content, text=name, variable=var)
            cb.pack(side="left", padx=(0, 10))
            self.content_checkboxes[name] = var

        # --- Cau hinh Dodge ---
        self.frame_dodge = ctk.CTkFrame(self.frame_config)
        self.frame_dodge.pack(fill="x", padx=10, pady=5)

        self.lbl_dodge = ctk.CTkLabel(self.frame_dodge, text="Dodge:")
        self.lbl_dodge.grid(row=0, column=0, padx=(0, 10), pady=5)

        self.lbl_dodge_key = ctk.CTkLabel(self.frame_dodge, text="Phim:")
        self.lbl_dodge_key.grid(row=0, column=1, pady=5)
        self.entry_dodge_key = ctk.CTkEntry(self.frame_dodge, width=80)
        self.entry_dodge_key.insert(0, getattr(config, 'DODGE_KEY', 'space'))
        self.entry_dodge_key.grid(row=0, column=2, padx=(0, 10), pady=5)

        self.lbl_dodge_mode = ctk.CTkLabel(self.frame_dodge, text="Che do:")
        self.lbl_dodge_mode.grid(row=0, column=3, pady=5)
        self.option_dodge_mode = ctk.CTkOptionMenu(
            self.frame_dodge,
            values=["off", "periodic", "near_monster", "aoi", "projectile", "all"],
            width=130
        )
        self.option_dodge_mode.set(getattr(config, 'DODGE_MODE', 'near_monster'))
        self.option_dodge_mode.grid(row=0, column=4, padx=(0, 10), pady=5)

        self.lbl_dodge_cd = ctk.CTkLabel(self.frame_dodge, text="Hoi (s):")
        self.lbl_dodge_cd.grid(row=0, column=5, pady=5)
        self.entry_dodge_cooldown = ctk.CTkEntry(self.frame_dodge, width=60)
        self.entry_dodge_cooldown.insert(0, str(getattr(config, 'DODGE_COOLDOWN', 2.0)))
        self.entry_dodge_cooldown.grid(row=0, column=6, padx=(0, 10), pady=5)

        self.lbl_dodge_dist = ctk.CTkLabel(self.frame_dodge, text="K/c pix:")
        self.lbl_dodge_dist.grid(row=0, column=7, pady=5)
        self.entry_dodge_threshold = ctk.CTkEntry(self.frame_dodge, width=60)
        self.entry_dodge_threshold.insert(0, str(getattr(config, 'DODGE_THRESHOLD', 250)))
        self.entry_dodge_threshold.grid(row=0, column=8, pady=5)

        # --- Zone 4: Cac nut dieu khien ---
        self.frame_buttons = ctk.CTkFrame(self.frame_top)
        self.frame_buttons.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        self.btn_start = ctk.CTkButton(
            self.frame_buttons,
            text="START BOT",
            fg_color="green",
            hover_color="darkgreen",
            command=self.start_bot
        )
        self.btn_start.pack(fill="x", padx=15, pady=(15, 10))

        self.btn_stop = ctk.CTkButton(
            self.frame_buttons,
            text="STOP BOT",
            fg_color="red",
            hover_color="darkred",
            state="disabled",
            command=self.stop_bot
        )
        self.btn_stop.pack(fill="x", padx=15, pady=(0, 10))

        self.btn_apply = ctk.CTkButton(
            self.frame_buttons,
            text="APPLY",
            fg_color="blue",
            hover_color="darkblue",
            command=self.apply_config
        )
        self.btn_apply.pack(fill="x", padx=15, pady=(0, 10))

        self.btn_revert = ctk.CTkButton(
            self.frame_buttons,
            text="REVERT",
            fg_color="gray",
            hover_color="darkgray",
            command=self.revert_config
        )
        self.btn_revert.pack(fill="x", padx=15, pady=(0, 15))

        # ==========================================
        # ZONE 2: DANH SACH KY NANG
        # ==========================================
        self.frame_skills = ctk.CTkFrame(self)
        self.frame_skills.grid(row=1, column=0, sticky="nsew", padx=15, pady=5)
        self.frame_skills.grid_columnconfigure(0, weight=1)
        self.frame_skills.grid_columnconfigure(1, weight=1)
        self.frame_skills.grid_rowconfigure(0, weight=1)

        # --- Opener ---
        self.frame_opener = ctk.CTkFrame(self.frame_skills)
        self.frame_opener.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        self.lbl_opener = ctk.CTkLabel(
            self.frame_opener,
            text="OPENER - Danh sach ky nang",
            font=ctk.CTkFont(weight="bold")
        )
        self.lbl_opener.pack(anchor="w", padx=10, pady=(5, 0))

        self.opener_rows = []
        self.frame_opener_skills = ctk.CTkScrollableFrame(self.frame_opener, height=120)
        self.frame_opener_skills.pack(fill="both", expand=True, padx=10, pady=(0, 5))

        self.btn_add_opener = ctk.CTkButton(
            self.frame_opener,
            text="+ Them ky nang",
            width=120,
            command=lambda: self.add_skill_row("opener")
        )
        self.btn_add_opener.pack(anchor="w", padx=10, pady=(0, 10))

        # --- Loop ---
        self.frame_loop = ctk.CTkFrame(self.frame_skills)
        self.frame_loop.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        self.lbl_loop = ctk.CTkLabel(
            self.frame_loop,
            text="LOOP - Danh sach ky nang",
            font=ctk.CTkFont(weight="bold")
        )
        self.lbl_loop.pack(anchor="w", padx=10, pady=(5, 0))

        self.loop_rows = []
        self.frame_loop_skills = ctk.CTkScrollableFrame(self.frame_loop, height=120)
        self.frame_loop_skills.pack(fill="both", expand=True, padx=10, pady=(0, 5))

        self.btn_add_loop = ctk.CTkButton(
            self.frame_loop,
            text="+ Them ky nang",
            width=120,
            command=lambda: self.add_skill_row("loop")
        )
        self.btn_add_loop.pack(anchor="w", padx=10, pady=(0, 10))

        # ==========================================
        # ZONE 3: BANG LOG
        # ==========================================
        self.frame_logs = ctk.CTkFrame(self)
        self.frame_logs.grid(row=2, column=0, sticky="nsew", padx=15, pady=(5, 15))
        self.frame_logs.grid_rowconfigure(0, weight=1)
        self.frame_logs.grid_columnconfigure(0, weight=1)

        self.lbl_logs = ctk.CTkLabel(self.frame_logs, text="Real-time Logs:")
        self.lbl_logs.pack(anchor="w", padx=10, pady=(5, 0))

        self.log_textbox = ctk.CTkTextbox(self.frame_logs, width=1000, height=200)
        self.log_textbox.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Load cau hinh da luu (neu co)
        self.load_gui_config()

        # Luu config khi dong cua so
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def log(self, message):
        """In log an toan tu bat ky thread nao bang cach dung after(0)."""
        def _append_log():
            self.log_textbox.insert("end", f"[{time.strftime('%H:%M:%S')}] {message}\n")
            self.log_textbox.see("end")
        self.after(0, _append_log)

    def add_skill_row(self, section):
        """Them 1 dong ky nang moi vao Opener hoac Loop."""
        if section == "opener":
            parent = self.frame_opener_skills
            rows = self.opener_rows
        else:
            parent = self.frame_loop_skills
            rows = self.loop_rows

        def remove(row):
            row.pack_forget()
            rows.remove(row)
            row.destroy()

        row = SkillRow(parent, on_remove=remove)
        row.pack(fill="x", pady=2)
        rows.append(row)

    def _clear_skill_rows(self, section):
        if section == "opener":
            rows = self.opener_rows
        else:
            rows = self.loop_rows
        for row in rows:
            row.pack_forget()
            row.destroy()
        rows.clear()

    def _load_skill_rows(self, skills, section):
        self._clear_skill_rows(section)
        for skill in skills:
            self.add_skill_row(section)
            self.opener_rows[-1].set_data(skill) if section == "opener" else self.loop_rows[-1].set_data(skill)

    @staticmethod
    def is_valid_hex(color):
        """Kiem tra chuoi co phai ma mau hex hop le (6 ky tu sau #)."""
        if not color or not isinstance(color, str):
            return False
        color = color.strip()
        if color.startswith("#"):
            color = color[1:]
        return len(color) == 6 and all(c in "0123456789abcdefABCDEF" for c in color)

    def _get_content_icons(self):
        """Liệt kê icon content tu thu muc icon_content/."""
        if not os.path.isdir("icon_content"):
            return []
        icons = []
        for f in os.listdir("icon_content"):
            if f.lower().endswith((".webp", ".png", ".jpg", ".jpeg")):
                icons.append(os.path.splitext(f)[0])
        return sorted(icons)

    def load_gui_config(self):
        """Doc cau hinh da luu tu file JSON va dien len GUI."""
        if not os.path.exists(CONFIG_FILE):
            self._load_skill_rows(config.SKILL_CONFIG.get("opener", []), "opener")
            self._load_skill_rows(config.SKILL_CONFIG.get("loop", []), "loop")
            return

        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
        except (json.JSONDecodeError, OSError):
            self._load_skill_rows(config.SKILL_CONFIG.get("opener", []), "opener")
            self._load_skill_rows(config.SKILL_CONFIG.get("loop", []), "loop")
            return

        if "GAME_REGION" in saved:
            config.GAME_REGION = tuple(saved["GAME_REGION"])
        if "HP_HEX_COLOR" in saved:
            config.HP_HEX_COLOR = saved["HP_HEX_COLOR"]
        if "LOOT_COLOR_PRIORITY_STR" in saved:
            config.LOOT_COLOR_PRIORITY_STR = saved["LOOT_COLOR_PRIORITY_STR"]
            config.LOOT_COLOR_PRIORITY = [
                c.strip() if c.strip().startswith("#") else "#" + c.strip()
                for c in saved["LOOT_COLOR_PRIORITY_STR"].split(">")
                if c.strip()
            ]
        if "PRIORITY_CURRENCIES" in saved:
            config.PRIORITY_CURRENCIES = saved["PRIORITY_CURRENCIES"]
        if "MAP_STATUS_REGION" in saved:
            config.MAP_STATUS_REGION = tuple(saved["MAP_STATUS_REGION"]) if saved["MAP_STATUS_REGION"] else None
        if "MAX_IDLE_SEARCH" in saved:
            config.MAX_IDLE_SEARCH = int(saved["MAX_IDLE_SEARCH"])
        if "DODGE_KEY" in saved:
            config.DODGE_KEY = saved["DODGE_KEY"]
        if "DODGE_COOLDOWN" in saved:
            config.DODGE_COOLDOWN = float(saved["DODGE_COOLDOWN"])
        if "DODGE_MODE" in saved:
            config.DODGE_MODE = saved["DODGE_MODE"]
        if "DODGE_THRESHOLD" in saved:
            config.DODGE_THRESHOLD = float(saved["DODGE_THRESHOLD"])
        if "SKILL_CONFIG" in saved:
            config.SKILL_CONFIG = saved["SKILL_CONFIG"]
        if "MAP_CONTENT_TARGETS" in saved:
            config.MAP_CONTENT_TARGETS = saved["MAP_CONTENT_TARGETS"]

        # Dien len cac entry
        if config.GAME_REGION:
            self.entry_region.delete(0, "end")
            self.entry_region.insert(0, ", ".join(str(x) for x in config.GAME_REGION))

        self.entry_hp_color.delete(0, "end")
        self.entry_hp_color.insert(0, config.HP_HEX_COLOR)

        self.entry_loot_priority.delete(0, "end")
        self.entry_loot_priority.insert(0, getattr(config, "LOOT_COLOR_PRIORITY_STR", "#ff0000 > #ffd700"))

        self.entry_currencies.delete(0, "end")
        self.entry_currencies.insert(0, ", ".join(config.PRIORITY_CURRENCIES))

        self.entry_map_status.delete(0, "end")
        if getattr(config, "MAP_STATUS_REGION", None):
            self.entry_map_status.insert(0, ", ".join(str(x) for x in config.MAP_STATUS_REGION))

        self.entry_idle.delete(0, "end")
        self.entry_idle.insert(0, str(getattr(config, "MAX_IDLE_SEARCH", 30)))

        self.entry_dodge_key.delete(0, "end")
        self.entry_dodge_key.insert(0, getattr(config, "DODGE_KEY", "space"))
        self.option_dodge_mode.set(getattr(config, "DODGE_MODE", "near_monster"))
        self.entry_dodge_cooldown.delete(0, "end")
        self.entry_dodge_cooldown.insert(0, str(getattr(config, "DODGE_COOLDOWN", 2.0)))
        self.entry_dodge_threshold.delete(0, "end")
        self.entry_dodge_threshold.insert(0, str(getattr(config, "DODGE_THRESHOLD", 250)))

        targets = set(getattr(config, "MAP_CONTENT_TARGETS", []))
        for name, var in self.content_checkboxes.items():
            var.set(name in targets)

        self._load_skill_rows(config.SKILL_CONFIG.get("opener", []), "opener")
        self._load_skill_rows(config.SKILL_CONFIG.get("loop", []), "loop")

    def save_gui_config(self):
        """Luu cau hinh hien tai tu config module ra file JSON."""
        data = {
            "GAME_REGION": list(config.GAME_REGION) if config.GAME_REGION else [],
            "HP_HEX_COLOR": config.HP_HEX_COLOR,
            "LOOT_COLOR_PRIORITY_STR": getattr(config, "LOOT_COLOR_PRIORITY_STR", ""),
            "PRIORITY_CURRENCIES": config.PRIORITY_CURRENCIES,
            "MAP_STATUS_REGION": list(config.MAP_STATUS_REGION) if config.MAP_STATUS_REGION else [],
            "MAX_IDLE_SEARCH": config.MAX_IDLE_SEARCH,
            "DODGE_KEY": config.DODGE_KEY,
            "DODGE_COOLDOWN": config.DODGE_COOLDOWN,
            "DODGE_MODE": config.DODGE_MODE,
            "DODGE_THRESHOLD": config.DODGE_THRESHOLD,
            "SKILL_CONFIG": config.SKILL_CONFIG,
            "MAP_CONTENT_TARGETS": getattr(config, "MAP_CONTENT_TARGETS", [])
        }
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError as e:
            self.log(f"Loi luu config: {e}")

    def _snip_region(self, entry, log_ok, log_cancel):
        """An tam GUI va mo cong cu keo chon vung, sau do ghi vao entry."""
        self.withdraw()
        time.sleep(0.2)

        def on_selected(region_tuple):
            self.deiconify()
            if region_tuple:
                region_str = f"{region_tuple[0]}, {region_tuple[1]}, {region_tuple[2]}, {region_tuple[3]}"
                entry.delete(0, "end")
                entry.insert(0, region_str)
                self.log(log_ok.format(region=region_str))
            else:
                self.log(log_cancel)

        ScreenSnipper(on_selected)

    def _snip_game_region(self):
        self._snip_region(
            self.entry_region,
            "Da cap nhat vung quet moi: ({region})",
            "Da huy chon vung quet."
        )

    def _snip_map_status(self):
        self._snip_region(
            self.entry_map_status,
            "Da cap nhat vung trang thai map: ({region})",
            "Da huy chon vung trang thai map."
        )

    def _collect_skills(self, rows):
        skills = []
        for row in rows:
            skill, err = row.get_data()
            if err:
                return None, err
            if skill:
                skills.append(skill)
        return skills, None

    def update_config_from_gui(self):
        """Validate va cap nhat du lieu tu GUI vao config. Tra ve list loi."""
        errors = []

        # 1. Vung quet
        game_region = None
        raw_region = self.entry_region.get().strip()
        try:
            coords = [int(x.strip()) for x in raw_region.split(",")]
            if len(coords) != 4:
                errors.append("Vung quet can dung 4 so: Left, Top, Width, Height")
            elif any(c < 0 for c in coords):
                errors.append("Toa do vung quet khong duoc am")
            elif coords[2] <= 0 or coords[3] <= 0:
                errors.append("Width va Height vung quet phai lon hon 0")
            else:
                game_region = tuple(coords)
        except ValueError:
            errors.append("Vung quet khong hop le (phai la so nguyen)")

        # 2. Ma Hex Thanh mau
        hp_hex_input = self.entry_hp_color.get().strip()
        if hp_hex_input and not hp_hex_input.startswith("#"):
            hp_hex_input = "#" + hp_hex_input
        if not self.is_valid_hex(hp_hex_input):
            errors.append("Ma Hex mau thanh mau khong hop le")

        # 3. Loot Priority Hex
        raw_priority = self.entry_loot_priority.get().strip()
        cleaned_priority = []
        for item in raw_priority.split(">"):
            code = item.strip()
            if not code:
                continue
            if not code.startswith("#"):
                code = "#" + code
            if not self.is_valid_hex(code):
                errors.append(f"Ma Hex loot khong hop le: {code}")
            else:
                cleaned_priority.append(code)
        if not cleaned_priority:
            errors.append("Danh sach ma Hex uu tien nhat do dang trong")

        # 4. Text Currencies
        raw_currencies = self.entry_currencies.get().strip()
        currencies = [c.strip().lower() for c in raw_currencies.split(",") if c.strip()]
        if not currencies:
            errors.append("Danh sach Currency uu tien dang trong")

        # 5. Vung trang thai map (tuy chon)
        map_status_region = None
        raw_map_status = self.entry_map_status.get().strip()
        if raw_map_status:
            try:
                map_coords = [int(x.strip()) for x in raw_map_status.split(",")]
                if len(map_coords) != 4:
                    errors.append("Vung trang thai map can dung 4 so")
                elif any(c < 0 for c in map_coords):
                    errors.append("Toa do vung trang thai map khong duoc am")
                elif map_coords[2] <= 0 or map_coords[3] <= 0:
                    errors.append("Width/Height vung trang thai map phai lon hon 0")
                else:
                    map_status_region = tuple(map_coords)
            except ValueError:
                errors.append("Vung trang thai map khong hop le (phai la so nguyen)")

        # 6. So buoc idle
        try:
            max_idle_search = int(self.entry_idle.get().strip())
            if max_idle_search <= 0:
                errors.append("So buoc idle phai lon hon 0")
        except ValueError:
            errors.append("So buoc idle khong hop le (phai la so nguyen)")

        # 7. Cau hinh Dodge
        dodge_key = self.entry_dodge_key.get().strip().lower()
        dodge_mode = self.option_dodge_mode.get().strip().lower()
        if dodge_mode not in ("off", "periodic", "near_monster", "aoi", "projectile", "all"):
            errors.append("Che do Dodge khong hop le (off / periodic / near_monster / aoi / projectile / all)")

        try:
            dodge_cooldown = float(self.entry_dodge_cooldown.get().strip())
            if dodge_cooldown < 0:
                errors.append("Thoi gian hoi Dodge khong duoc am")
        except ValueError:
            errors.append("Thoi gian hoi Dodge khong hop le (phai la so)")

        try:
            dodge_threshold = float(self.entry_dodge_threshold.get().strip())
            if dodge_threshold <= 0:
                errors.append("Khoang cach kich hoat Dodge phai lon hon 0")
        except ValueError:
            errors.append("Khoang cach kich hoat Dodge khong hop le (phai la so)")

        # 8. Skill Config
        opener_skills, opener_err = self._collect_skills(self.opener_rows)
        loop_skills, loop_err = self._collect_skills(self.loop_rows)
        if opener_err:
            errors.append(f"Opener: {opener_err}")
        if loop_err:
            errors.append(f"Loop: {loop_err}")

        if not opener_skills and not loop_skills:
            errors.append("Phai co it nhat 1 ky nang o Opener hoac Loop")

        if errors:
            return errors

        # Cap nhat config khi tat ca deu hop le
        config.GAME_REGION = game_region
        config.HP_HEX_COLOR = hp_hex_input
        config.LOOT_COLOR_PRIORITY_STR = raw_priority
        config.LOOT_COLOR_PRIORITY = cleaned_priority
        config.PRIORITY_CURRENCIES = currencies
        config.MAP_STATUS_REGION = map_status_region
        config.MAX_IDLE_SEARCH = max_idle_search
        config.DODGE_KEY = dodge_key
        config.DODGE_COOLDOWN = dodge_cooldown
        config.DODGE_MODE = dodge_mode
        config.DODGE_THRESHOLD = dodge_threshold
        config.SKILL_CONFIG = {
            "opener": opener_skills,
            "loop": loop_skills
        }

        selected_content = [name for name, var in self.content_checkboxes.items() if var.get()]
        config.MAP_CONTENT_TARGETS = selected_content

        return []

    def apply_config(self):
        """Ap dung va luu cau hinh hien tai tu GUI."""
        errors = self.update_config_from_gui()
        if errors:
            self.log("Loi cau hinh:")
            for err in errors:
                self.log(f"  - {err}")
            return False
        self.save_gui_config()
        self.log("Da ap dung va luu cau hinh.")
        return True

    def revert_config(self):
        """Khoi phuc cau hinh da luu gan nhat."""
        if not os.path.exists(CONFIG_FILE):
            self.log("Chua co file cau hinh da luu. Giu nguyen cau hinh hien tai.")
            return
        self.load_gui_config()
        self.log("Da khoi phuc cau hinh da luu.")

    def start_bot(self):
        if not self.apply_config():
            return
        self.bot_running = True
        self.btn_start.configure(state="disabled")
        self.btn_stop.configure(state="normal")

        self.log("Bat dau chay Bot... Chuyen sang cua so Game trong 2 giay!")

        self.bot_thread = threading.Thread(target=self.run_bot_loop, daemon=True)
        self.bot_thread.start()

    def stop_bot(self):
        self.bot_running = False
        self.btn_start.configure(state="normal")
        self.btn_stop.configure(state="disabled")
        self.log("Da dung Bot!")

    def on_closing(self):
        """Dung bot va luu config truoc khi dong cua so."""
        self.bot_running = False
        if self.bot_thread and self.bot_thread.is_alive():
            self.log("Dang dung bot truoc khi dong cua so...")
            self.bot_thread.join(timeout=2.5)
        self.apply_config()
        self.destroy()

    def run_bot_loop(self):
        combo = MageComboState(config.SKILL_CONFIG)
        tracker = AdvancedMapTracker()
        dodge = DodgeManager()
        has_opener = bool(config.SKILL_CONFIG.get("opener"))
        in_combat = False
        combat_idle = 0
        combat_timeout = getattr(config, "COMBAT_TIMEOUT", 5)
        unstuck_threshold = getattr(config, "UNSTUCK_THRESHOLD", 12)
        unstuck_duration = getattr(config, "UNSTUCK_DURATION", 1.5)
        unstuck_triggered = False
        last_target_pos = None

        time.sleep(2.0)  # Cho Alt+Tab vao game

        while self.bot_running:
            tracker.check_map_complete_text()

            if tracker.should_exit_map():
                self.log("Map hoan thanh. Dung bot.")
                self.bot_running = False
                self.btn_start.configure(state="normal")
                self.btn_stop.configure(state="disabled")
                break

            monster_pos = scan_monster_hp()
            has_loot = scan_priority_loot_direct()
            tracker.update_idle(monster_pos, has_loot)

            # 0. DODGE
            if dodge.try_dodge(monster_pos=monster_pos, game_region=config.GAME_REGION):
                self.log(f"Da nhan Dodge ({config.DODGE_MODE})")

            # 1. CO QUA
            if monster_pos:
                last_target_pos = monster_pos
                if not in_combat:
                    # Giao tranh moi: dung Opener 1 lan
                    in_combat = True
                    combat_idle = 0
                    self.log(f"Phat hien quai moi tai {monster_pos} -> Bat dau Opener")
                    if has_opener:
                        combo.reset_map()
                    if combo.cast_next_skill(target_pos=monster_pos):
                        dodge.record_cast(target_pos=monster_pos)
                else:
                    # Dang giao tranh: tiep tuc Loop (hoac Opener neu chua xong)
                    self.log(f"Quai van con tai {monster_pos} -> Tung skill tiep theo")
                    if combo.cast_next_skill(target_pos=monster_pos):
                        dodge.record_cast(target_pos=monster_pos)
                continue

            # 2. KHONG QUA
            if in_combat:
                combat_idle += 1
                if combat_idle >= combat_timeout:
                    in_combat = False
                    self.log("Het quai, ket thuc giao tranh. Chuyen sang loot")
                else:
                    # Van trong giao tranh, tiep tuc cast Loop lien tuc
                    if has_opener and combo.is_opener_done:
                        if combo.cast_next_skill(target_pos=last_target_pos):
                            dodge.record_cast(target_pos=last_target_pos)
                    elif not has_opener:
                        if combo.cast_next_skill(target_pos=last_target_pos):
                            dodge.record_cast(target_pos=last_target_pos)

            # 3. TRANG THAI LOOT
            if not in_combat:
                if has_loot:
                    self.log("Da click nhat mon do uu tien!")

                # 4. MOVE
                if tracker.idle_steps >= unstuck_threshold and not unstuck_triggered:
                    unstuck_triggered = True
                    self.log(f"Co the bi ket ({tracker.idle_steps} buoc). Chay thang de thoat!")
                    force_unstuck_step(unstuck_duration)
                else:
                    random_step()

                # Reset co bao ket neu da thoat khoi trang thai idle
                if tracker.idle_steps == 0:
                    unstuck_triggered = False

            time.sleep(0.1)

if __name__ == "__main__":
    app = BotGUI()
    app.mainloop()
