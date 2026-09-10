import random
import time

import cv2
import numpy as np
import pyautogui
from PIL import Image

import config

# Thu OCR (Tesseract) tuy chon
try:
    import pytesseract
    _TESSERACT_OK = True
except Exception:
    pytesseract = None
    _TESSERACT_OK = False

pyautogui.PAUSE = 0.05

def hex_to_hsv_range(hex_str, tolerance=20):
    """
    Chuyen ma Hex (vi du #aaaaaa) sang dai HSV (Lower, Upper)
    tolerance: Do lech mau cho phep trong game (de quet duoc ca khi do bong)
    """
    hex_str = hex_str.strip().lstrip('#')
    # Chuyen Hex sang RGB
    r = int(hex_str[0:2], 16)
    g = int(hex_str[2:4], 16)
    b = int(hex_str[4:6], 16)

    # Chuyen RGB sang HSV bang OpenCV
    rgb_pixel = np.uint8([[[r, g, b]]])
    hsv_pixel = cv2.cvtColor(rgb_pixel, cv2.COLOR_RGB2HSV)[0][0]

    h, s, v = hsv_pixel[0], hsv_pixel[1], hsv_pixel[2]

    # Tao dai mau Lower va Upper xung quanh gia tri HSV vua tinh
    lower_hsv = np.array([max(0, h - tolerance), max(0, s - 40), max(0, v - 40)])
    upper_hsv = np.array([min(179, h + tolerance), min(255, s + 40), min(255, v + 40)])

    return lower_hsv, upper_hsv

def scan_priority_loot_direct():
    if not hasattr(config, 'LOOT_COLOR_PRIORITY') or not config.LOOT_COLOR_PRIORITY:
        return False

    region = getattr(config, 'GAME_REGION', None)

    # Chup anh dung vung crop (neu co cau hinh)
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

                print(f"-> [LOOT] Click ({loot_x}, {loot_y}) thuoc dai {hex_code}")
                pyautogui.click(loot_x, loot_y)
                time.sleep(0.6)
                return True

    return False


def scan_and_interact_loot():
    """Quet mau vang, neu thay Ruong/Do thi click chuot truc tiep vao de mo/nhat."""
    region = getattr(config, 'GAME_REGION', None)
    
    # 1. Chup anh dung vung crop (neu co cau hinh)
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
            # 2. Quy doi toa do tu Crop Image -> Toa do man hinh thuc te (Screen Coordinates)
            loot_x = offset_x + x + w // 2
            loot_y = offset_y + y + h // 2
            
            print(f"-> [LOOT] Tim thay Ruong/Do tai ({loot_x}, {loot_y}). Dang click...")
            
            # 3. Di chuyen & Click dung vi tri thuc te
            pyautogui.moveTo(loot_x, loot_y, duration=0.1)
            pyautogui.click(button=config.LOOT_CLICK_MODE, clicks=config.LOOT_CLICK_COUNT)
            
            time.sleep(1.0)
            return True
            
    return False

def scan_monster_hp():
    hp_hex = getattr(config, 'HP_HEX_COLOR', '#ff0000')
    lower_hsv, upper_hsv = hex_to_hsv_range(hp_hex, tolerance=25)

    # Chup anh dung vung crop (neu co cau hinh)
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
            # Toa do thuc te tren man hinh = Toa do khung cat + Offset man hinh
            monster_x = offset_x + x + w // 2
            monster_y = offset_y + y + h + 25
            return (monster_x, monster_y)
            
    return None

def random_step():
    """Mo phong 1 buoc nhich ngau nhien."""
    keys = random.choice(config.MOVE_DIRECTIONS)
    duration = random.uniform(config.STEP_DURATION_MIN, config.STEP_DURATION_MAX)

    for k in keys:
        pyautogui.keyDown(k)
    time.sleep(duration)
    for k in keys:
        pyautogui.keyUp(k)

class AdvancedMapTracker:
    """Theo doi trang thai map: boss chet, het content xung quanh, nen dung."""
    def __init__(self, max_idle_search=None, ocr_check_interval=2.0):
        self.boss_killed = False
        self.idle_steps = 0
        self.max_idle_search = max_idle_search or getattr(config, "MAX_IDLE_SEARCH", 30)
        self.ocr_available = _TESSERACT_OK
        self.last_ocr_time = 0.0
        self.ocr_check_interval = ocr_check_interval

    def check_map_complete_text(self, force=False):
        """
        Dung OCR (Tesseract) quet dong chu "Map Complete" tren HUD.
        Chi chay sau moi khoang thoi gian (hoac force=True) de tiet kiem CPU.
        """
        if not self.ocr_available:
            return

        now = time.time()
        if not force and now - self.last_ocr_time < self.ocr_check_interval:
            return
        self.last_ocr_time = now

        region = getattr(config, "MAP_STATUS_REGION", None)
        if not region or len(region) != 4 or region[2] <= 0 or region[3] <= 0:
            return

        try:
            screenshot = pyautogui.screenshot(region=region)
            text = pytesseract.image_to_string(Image.fromarray(np.array(screenshot))).lower()
            keywords = getattr(config, "MAP_COMPLETE_KEYWORDS", ["map complete", "map completed"])
            for kw in keywords:
                if kw in text:
                    self.boss_killed = True
                    print("[MAP TRACKER] Phat hien 'Map Complete' qua OCR!")
                    break
        except Exception as e:
            print(f"[MAP TRACKER] OCR loi: {e}")

    def update_idle(self, monster_pos, has_loot):
        """Cap nhat so buoc idle dua tren viec co quai/loot khong."""
        if monster_pos is None and not has_loot:
            self.idle_steps += 1
        else:
            self.idle_steps = 0

    def should_exit_map(self):
        """
        Dieu kien thoat map:
        - PHAI tieu diet xong Boss (boss_killed = True)
          VA khong con quai/loot xung quanh (idle_steps >= max_idle_search)
        - HOAC safety timeout (idle_steps >= max_idle_search * 3) de tranh mac ket
        """
        if self.boss_killed and self.idle_steps >= self.max_idle_search:
            return True
        if self.idle_steps >= self.max_idle_search * 3:
            return True
        return False

class MageComboState:
    """Quan ly trang thai combo Opener (Q-E) -> Loop (Space-E)."""
    def __init__(self, skill_config):
        self.config = skill_config
        self.is_opener_done = len(skill_config.get("opener", [])) == 0
        self.opener_index = 0
        self.loop_index = 0

    def reset_map(self):
        if self.config.get("opener"):
            print("\n=== RESET MAP: Bat dau lai chuoi ky nang tu Q ===")
        self.is_opener_done = len(self.config.get("opener", [])) == 0
        self.opener_index = 0
        self.loop_index = 0

    def _cast_skill(self, skill):
        """Thuc hien 1 ky nang: thuong (press) hoac niem (channel hold)."""
        if skill.get("type") == "channel":
            pyautogui.keyDown(skill['key'])
            time.sleep(skill.get('hold_time', skill.get('cast_delay', 0.5)))
            pyautogui.keyUp(skill['key'])
            time.sleep(skill.get('cast_delay', 0.0))
        else:
            pyautogui.press(skill['key'])
            time.sleep(skill['cast_delay'])

    def cast_next_skill(self, target_pos=None):
        if not self.is_opener_done:
            opener = self.config.get("opener", [])
            if not opener:
                self.is_opener_done = True
                return
            skill = opener[self.opener_index]
            if target_pos and skill["key"] in ['q', 'e']:
                pyautogui.moveTo(target_pos[0], target_pos[1], duration=0.05)

            print(f"-> [OPENER] Cast: {skill['name']} ({skill['key']})")
            self._cast_skill(skill)

            self.opener_index += 1
            if self.opener_index >= len(opener):
                self.is_opener_done = True
                print("-> [XONG OPENER] Chuyen sang Vong lap")
        else:
            loop = self.config.get("loop", [])
            if not loop:
                return
            skill = loop[self.loop_index]
            if target_pos and skill["key"] == 'e':
                pyautogui.moveTo(target_pos[0], target_pos[1], duration=0.05)

            print(f"-> [LOOP] Cast: {skill['name']} ({skill['key']})")
            self._cast_skill(skill)

            self.loop_index = (self.loop_index + 1) % len(loop)
