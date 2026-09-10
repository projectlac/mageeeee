import random
import time

import cv2
import numpy as np
import pyautogui

import config

pyautogui.PAUSE = 0.05

def hex_to_hsv_range(hex_str, tolerance=20):
    """
    Chuyển mã Hex (ví dụ #aaaaaa) sang dải HSV (Lower, Upper)
    tolerance: Độ lệch màu cho phép trong game (để quét được cả khi đổ bóng)
    """
    hex_str = hex_str.strip().lstrip('#')
    # Chuyển Hex sang RGB
    r = int(hex_str[0:2], 16)
    g = int(hex_str[2:4], 16)
    b = int(hex_str[4:6], 16)

    # Chuyển RGB sang HSV bằng OpenCV
    rgb_pixel = np.uint8([[[r, g, b]]])
    hsv_pixel = cv2.cvtColor(rgb_pixel, cv2.COLOR_RGB2HSV)[0][0]

    h, s, v = hsv_pixel[0], hsv_pixel[1], hsv_pixel[2]

    # Tạo dải màu Lower và Upper xung quanh giá trị HSV vừa tính
    lower_hsv = np.array([max(0, h - tolerance), max(0, s - 40), max(0, v - 40)])
    upper_hsv = np.array([min(179, h + tolerance), min(255, s + 40), min(255, v + 40)])

    return lower_hsv, upper_hsv

def scan_priority_loot_direct():
    if not hasattr(config, 'LOOT_COLOR_PRIORITY') or not config.LOOT_COLOR_PRIORITY:
        return False

    region = getattr(config, 'GAME_REGION', None)

    # Chụp ảnh đúng vùng crop (nếu có cấu hình)
    if region and len(region) == 4 and region[2] > 0 and region[3] > 0:
        screenshot = pyautogui.screenshot(region=region)
        offset_x, offset_y = region[0], region[1]
    else:
        screenshot = pyautogui.screenshot()
        offset_x, offset_y = 0, 0

    frame = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
    hsv_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    for hex_code in config.LOOT_COLOR_PRIORITY:
        if not hex_code.startswith('#'):
            continue

        lower_hsv, upper_hsv = hex_to_hsv_range(hex_code)
        mask = cv2.inRange(hsv_frame, lower_hsv, upper_hsv)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            if w > config.LOOT_SIZE_MIN and h > config.LOOT_SIZE_MIN:
                loot_x = offset_x + x + w // 2
                loot_y = offset_y + y + h // 2

                print(f"-> [LOOT] Click ({loot_x}, {loot_y}) thuộc dải {hex_code}")
                pyautogui.click(loot_x, loot_y)
                time.sleep(0.6)
                return True

    return False


def scan_and_interact_loot():
    """Quét màu vàng, nếu thấy Rương/Đồ thì click chuột trực tiếp vào để mở/nhặt."""
    region = getattr(config, 'GAME_REGION', None)
    
    # 1. Chụp ảnh đúng vùng crop (nếu có cấu hình)
    if region and len(region) == 4 and region[2] > 0 and region[3] > 0:
        screenshot = pyautogui.screenshot(region=region)
        offset_x, offset_y = region[0], region[1]
    else:
        screenshot = pyautogui.screenshot()
        offset_x, offset_y = 0, 0

    frame = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    mask = cv2.inRange(hsv, config.LOWER_LOOT_YELLOW, config.UPPER_LOOT_YELLOW)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if w > config.LOOT_SIZE_MIN and h > config.LOOT_SIZE_MIN:
            # 2. Quy đổi tọa độ từ Crop Image -> Tọa độ màn hình thực tế (Screen Coordinates)
            loot_x = offset_x + x + w // 2
            loot_y = offset_y + y + h // 2
            
            print(f"-> [LOOT] Tìm thấy Rương/Đồ tại ({loot_x}, {loot_y}). Đang click...")
            
            # 3. Di chuyển & Click đúng vị trí thực tế
            pyautogui.moveTo(loot_x, loot_y, duration=0.1)
            pyautogui.click(button=config.LOOT_CLICK_MODE, clicks=config.LOOT_CLICK_COUNT)
            
            time.sleep(1.0)
            return True
            
    return False

def scan_monster_hp():
    hp_hex = getattr(config, 'HP_HEX_COLOR', '#ff0000')
    lower_hsv, upper_hsv = hex_to_hsv_range(hp_hex, tolerance=25)

    # Chụp ảnh đúng vùng crop (nếu có cấu hình)
    region = getattr(config, 'GAME_REGION', None)
    if region and len(region) == 4 and region[2] > 0 and region[3] > 0:
        screenshot = pyautogui.screenshot(region=region)
        offset_x, offset_y = region[0], region[1]
    else:
        screenshot = pyautogui.screenshot()
        offset_x, offset_y = 0, 0

    frame = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    mask = cv2.inRange(hsv, lower_hsv, upper_hsv)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if config.HP_BAR_WIDTH_MIN < w < config.HP_BAR_WIDTH_MAX and config.HP_BAR_HEIGHT_MIN < h < config.HP_BAR_HEIGHT_MAX:
            # Tọa độ thực tế trên màn hình = Tọa độ khung cắt + Offset màn hình
            monster_x = offset_x + x + w // 2
            monster_y = offset_y + y + h + 25
            return (monster_x, monster_y)
            
    return None

def random_step():
    """Mô phỏng 1 bước nhích ngẫu nhiên."""
    keys = random.choice(config.MOVE_DIRECTIONS)
    duration = random.uniform(config.STEP_DURATION_MIN, config.STEP_DURATION_MAX)

    for k in keys:
        pyautogui.keyDown(k)
    time.sleep(duration)
    for k in keys:
        pyautogui.keyUp(k)

class MageComboState:
    """Quản lý trạng thái combo Opener (Q-E) -> Loop (Space-E)."""
    def __init__(self, skill_config):
        self.config = skill_config
        self.is_opener_done = False
        self.opener_index = 0
        self.loop_index = 0

    def reset_map(self):
        print("\n=== RESET MAP: Bắt đầu lại chuỗi kỹ năng từ Q ===")
        self.is_opener_done = False
        self.opener_index = 0
        self.loop_index = 0

    def cast_next_skill(self, target_pos=None):
        if not self.is_opener_done:
            skill = self.config["opener"][self.opener_index]
            if target_pos and skill["key"] in ['q', 'e']:
                pyautogui.moveTo(target_pos[0], target_pos[1], duration=0.05)

            print(f"-> [OPENER] Cast: {skill['name']} ({skill['key']})")
            pyautogui.press(skill['key'])
            time.sleep(skill['cast_delay'])

            self.opener_index += 1
            if self.opener_index >= len(self.config["opener"]):
                self.is_opener_done = True
                print("-> [XONG OPENER] Chuyển sang Vòng lặp: Lướt -> E")
        else:
            skill = self.config["loop"][self.loop_index]
            if target_pos and skill["key"] == 'e':
                pyautogui.moveTo(target_pos[0], target_pos[1], duration=0.05)

            print(f"-> [LOOP] Cast: {skill['name']} ({skill['key']})")
            pyautogui.press(skill['key'])
            time.sleep(skill['cast_delay'])

            self.loop_index = (self.loop_index + 1) % len(self.config["loop"])
