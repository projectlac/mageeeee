import threading
import time
import tkinter as tk
import customtkinter as ctk

import config
from bot_engine import MageComboState, random_step, scan_monster_hp, scan_priority_loot_direct

# Cấu hình giao diện Dark Mode chuẩn CustomTkinter
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class ScreenSnipper(ctk.CTkToplevel):
    """Cửa sổ lớp phủ trong suốt cho phép kéo thả chọn vùng quét màn hình."""
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        self.start_x = None
        self.start_y = None
        self.rect_id = None

        # Cấu hình phủ toàn màn hình, trong suốt nhẹ
        self.attributes('-fullscreen', True)
        self.attributes('-alpha', 0.3)
        self.attributes('-topmost', True)
        self.config(cursor="cross")

        self.canvas = tk.Canvas(self, cursor="cross", bg="gray")
        self.canvas.pack(fill="both", expand=True)

        # Bắt sự kiện chuột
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


class BotGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Mage Game Bot - Control Panel")
        self.geometry("620x720")
        self.resizable(False, False)

        self.bot_running = False
        self.bot_thread = None

        # ==========================================
        # 1. TIÊU ĐỀ & ĐIỀU KHIỂN CHÍNH
        # ==========================================
        self.title_label = ctk.CTkLabel(
            self, 
            text="MAGE AUTOMATION BOT", 
            font=ctk.CTkFont(size=20, weight="bold")
        )
        self.title_label.pack(pady=12)

        self.frame_controls = ctk.CTkFrame(self)
        self.frame_controls.pack(fill="x", padx=20, pady=5)

        self.btn_start = ctk.CTkButton(
            self.frame_controls, 
            text="START BOT", 
            fg_color="green", 
            hover_color="darkgreen", 
            command=self.start_bot
        )
        self.btn_start.pack(side="left", padx=10, pady=10, expand=True)

        self.btn_stop = ctk.CTkButton(
            self.frame_controls, 
            text="STOP BOT", 
            fg_color="red", 
            hover_color="darkred", 
            state="disabled", 
            command=self.stop_bot
        )
        self.btn_stop.pack(side="right", padx=10, pady=10, expand=True)

        # ==========================================
        # 2. KHUNG CẤU HÌNH (CONFIG)
        # ==========================================
        self.frame_config = ctk.CTkFrame(self)
        self.frame_config.pack(fill="x", padx=20, pady=10)

        # Ô 1: Vùng Quét Màn Hình + Nút Kéo Thả Snipping
        self.lbl_region = ctk.CTkLabel(
            self.frame_config, 
            text="Vùng quét màn hình (Left, Top, Width, Height):"
        )
        self.lbl_region.pack(anchor="w", padx=10, pady=(5, 0))

        self.frame_region_input = ctk.CTkFrame(self.frame_config, fg_color="transparent")
        self.frame_region_input.pack(fill="x", padx=10, pady=(0, 10))

        self.entry_region = ctk.CTkEntry(self.frame_region_input, width=410)
        default_region = getattr(config, 'GAME_REGION', (0, 0, 1920, 1080))
        region_str = f"{default_region[0]}, {default_region[1]}, {default_region[2]}, {default_region[3]}" if default_region else "0, 0, 1920, 1080"
        self.entry_region.insert(0, region_str)
        self.entry_region.pack(side="left", padx=(0, 10))

        self.btn_snip = ctk.CTkButton(
            self.frame_region_input, 
            text="✂ Kéo chọn vùng", 
            width=130, 
            command=self.open_snipper
        )
        self.btn_snip.pack(side="right")

        # Ô 2: Mã Hex màu thanh máu Quái
        self.lbl_hp_color = ctk.CTkLabel(
            self.frame_config, 
            text="Mã Hex màu thanh máu Quái (Ví dụ: #ff0000):"
        )
        self.lbl_hp_color.pack(anchor="w", padx=10, pady=(0, 0))
        
        self.entry_hp_color = ctk.CTkEntry(self.frame_config, width=560)
        self.entry_hp_color.insert(0, getattr(config, 'HP_HEX_COLOR', "#ff0000"))
        self.entry_hp_color.pack(padx=10, pady=(0, 10))

        # Ô 3: Thứ tự mã Hex ưu tiên nhặt đồ (Loot Filter Priority)
        self.lbl_loot_priority = ctk.CTkLabel(
            self.frame_config, 
            text="Thứ tự mã Hex ưu tiên nhặt (Dùng dấu '>'):"
        )
        self.lbl_loot_priority.pack(anchor="w", padx=10, pady=(0, 0))
        
        default_loot_str = getattr(config, 'LOOT_COLOR_PRIORITY_STR', "#ff0000 > #ffd700 > #00ff00 > #aaaaaa")
        self.entry_loot_priority = ctk.CTkEntry(self.frame_config, width=560)
        self.entry_loot_priority.insert(0, default_loot_str)
        self.entry_loot_priority.pack(padx=10, pady=(0, 10))

        # Ô 4: Currency Text (Dự phòng)
        self.lbl_currencies = ctk.CTkLabel(
            self.frame_config, 
            text="Priority Currencies Text (Phân cách bằng dấu phẩy):"
        )
        self.lbl_currencies.pack(anchor="w", padx=10, pady=(0, 0))
        
        default_currencies = ", ".join(getattr(config, 'PRIORITY_CURRENCIES', ["divine orb", "exalted orb"]))
        self.entry_currencies = ctk.CTkEntry(self.frame_config, width=560)
        self.entry_currencies.insert(0, default_currencies)
        self.entry_currencies.pack(padx=10, pady=(0, 10))

        # ==========================================
        # 3. MÀN HÌNH LOGS TRỰC QUAN
        # ==========================================
        self.lbl_logs = ctk.CTkLabel(self, text="Real-time Logs:")
        self.lbl_logs.pack(anchor="w", padx=20)

        self.log_textbox = ctk.CTkTextbox(self, width=580, height=180)
        self.log_textbox.pack(padx=20, pady=(0, 15))

    def log(self, message):
        """In log trực tiếp lên màn hình GUI."""
        self.log_textbox.insert("end", f"[{time.strftime('%H:%M:%S')}] {message}\n")
        self.log_textbox.see("end")

    def open_snipper(self):
        """Ẩn tạm GUI và mở công cụ kéo chọn vùng."""
        self.withdraw()
        time.sleep(0.2)
        ScreenSnipper(self.on_area_selected)

    def on_area_selected(self, region_tuple):
        """Callback nhận tọa độ vừa kéo chọn."""
        self.deiconify()
        if region_tuple:
            region_str = f"{region_tuple[0]}, {region_tuple[1]}, {region_tuple[2]}, {region_tuple[3]}"
            self.entry_region.delete(0, "end")
            self.entry_region.insert(0, region_str)
            self.log(f"Đã cập nhật vùng quét mới: ({region_str})")
        else:
            self.log("Đã hủy chọn vùng quét.")

    def update_config_from_gui(self):
        """Lưu toàn bộ dữ liệu trên GUI vào config."""
        # 1. Vùng quét
        raw_region = self.entry_region.get().strip()
        try:
            coords = [int(x.strip()) for x in raw_region.split(",")]
            config.GAME_REGION = tuple(coords) if len(coords) == 4 else None
        except ValueError:
            config.GAME_REGION = None

        # 2. Mã Hex Thanh máu
        hp_hex_input = self.entry_hp_color.get().strip()
        if hp_hex_input and not hp_hex_input.startswith("#"):
            hp_hex_input = "#" + hp_hex_input
        config.HP_HEX_COLOR = hp_hex_input

        # 3. Loot Priority Hex
        raw_priority = self.entry_loot_priority.get().strip()
        config.LOOT_COLOR_PRIORITY_STR = raw_priority
        cleaned_priority = []
        for item in raw_priority.split(">"):
            code = item.strip()
            if code:
                if not code.startswith("#"):
                    code = "#" + code
                cleaned_priority.append(code)
        config.LOOT_COLOR_PRIORITY = cleaned_priority

        # 4. Text Currencies
        raw_currencies = self.entry_currencies.get().strip()
        config.PRIORITY_CURRENCIES = [c.strip().lower() for c in raw_currencies.split(",") if c.strip()]

        self.log(f"Đã lưu Cấu hình -> Vùng quét: {config.GAME_REGION} | Màu HP: {config.HP_HEX_COLOR}")

    def start_bot(self):
        self.update_config_from_gui()
        self.bot_running = True
        self.btn_start.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        
        self.log("Bắt đầu chạy Bot... Chuyển sang cửa sổ Game trong 2 giây!")
        
        self.bot_thread = threading.Thread(target=self.run_bot_loop, daemon=True)
        self.bot_thread.start()

    def stop_bot(self):
        self.bot_running = False
        self.btn_start.configure(state="normal")
        self.btn_stop.configure(state="disabled")
        self.log("Đã dừng Bot!")

    def run_bot_loop(self):
        combo = MageComboState(config.SKILL_CONFIG)
        combo.reset_map()

        time.sleep(2.0)  # Chờ Alt+Tab vào game

        while self.bot_running:
            # 1. COMBAT
            monster_pos = scan_monster_hp()
            if monster_pos:
                self.log(f"Phát hiện quái tại {monster_pos} -> Tung skill")
                combo.cast_next_skill(target_pos=monster_pos)
                continue

            # 2. LOOT
            has_loot = scan_priority_loot_direct()
            if has_loot:
                self.log("Đã click nhặt món đồ ưu tiên!")
                continue

            # 3. MOVE
            random_step()
            time.sleep(0.1)

if __name__ == "__main__":
    app = BotGUI()
    app.mainloop()