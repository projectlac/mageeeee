import math
import os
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

class SmartMover:
    """Di chuyen thong minh hon: giu huong nhieu buoc, tranh chay nguoc, co chuc nang thoat khoi."""
    def __init__(self, turn_chance=0.3, burst_min=3, burst_max=6):
        self.turn_chance = getattr(config, "TURN_CHANCE", turn_chance)
        self.burst_min = getattr(config, "BURST_MIN", burst_min)
        self.burst_max = getattr(config, "BURST_MAX", burst_max)
        self.directions = config.MOVE_DIRECTIONS
        self.current_index = random.randrange(len(self.directions)) if self.directions else 0
        self.burst_remaining = random.randint(self.burst_min, self.burst_max)
        self.opposites = self._build_opposites()

    def _build_opposites(self):
        key_opposites = {'w': 's', 's': 'w', 'a': 'd', 'd': 'a'}
        opposites = {}
        for i, keys in enumerate(self.directions):
            opp = sorted([key_opposites.get(k, k) for k in keys])
            for j, other in enumerate(self.directions):
                if sorted(other) == opp:
                    opposites[i] = j
                    break
        return opposites

    def _pick_direction(self):
        if self.burst_remaining > 0:
            self.burst_remaining -= 1
            return self.current_index

        if random.random() > self.turn_chance:
            # Tiep tuc huong cu, reset burst
            self.burst_remaining = random.randint(self.burst_min, self.burst_max) - 1
            return self.current_index

        # Doi huong, tranh chay nguoc
        new_index = random.randrange(len(self.directions))
        opp = self.opposites.get(self.current_index)
        while opp is not None and new_index == opp:
            new_index = random.randrange(len(self.directions))

        self.current_index = new_index
        self.burst_remaining = random.randint(self.burst_min, self.burst_max) - 1
        return self.current_index

    def random_step(self):
        """Thuc hien 1 buoc di, uu tien giu huong va tranh di nguoc."""
        if not self.directions:
            return
        index = self._pick_direction()
        keys = self.directions[index]
        duration = random.uniform(config.STEP_DURATION_MIN, config.STEP_DURATION_MAX)

        for k in keys:
            pyautogui.keyDown(k)
        time.sleep(duration)
        for k in keys:
            pyautogui.keyUp(k)

    def force_unstuck(self, duration=1.5):
        """Chay thang 1 huong ngau nhien trong khoang thoi gian dai de thoat khoi cho ket."""
        if not self.directions:
            return
        # Chon huong khac hien tai neu co the, khong can tranh nguoc
        new_index = random.randrange(len(self.directions))
        while new_index == self.current_index and len(self.directions) > 1:
            new_index = random.randrange(len(self.directions))
        self.current_index = new_index
        self.burst_remaining = random.randint(self.burst_min, self.burst_max)

        keys = self.directions[self.current_index]
        for k in keys:
            pyautogui.keyDown(k)
        time.sleep(duration)
        for k in keys:
            pyautogui.keyUp(k)


# Module-level instance de random_step() va force_unstuck_step() duoc goi don gian
_smart_mover = None


def _get_smart_mover():
    global _smart_mover
    if _smart_mover is None:
        _smart_mover = SmartMover()
    return _smart_mover


def random_step():
    """Mo phong 1 buoc nhich ngau nhien (da toi uu de tranh quay vong 1 cho)."""
    _get_smart_mover().random_step()


def force_unstuck_step(duration=1.5):
    """Chay thang 1 huong de thoat khoi khi bi ket."""
    _get_smart_mover().force_unstuck(duration)


class AoeDetector:
    """Phat hien cac hieu ung AOE tren mat dat (vong tron, vong tron xep chong)."""
    def __init__(self, lower_hsv=None, upper_hsv=None, hsv_ranges=None, min_area=None, dilate_iter=None, safe_margin=None):
        self.lower = np.array(lower_hsv or getattr(config, "AOE_HSV_LOWER", [0, 0, 120]), dtype=np.uint8)
        self.upper = np.array(upper_hsv or getattr(config, "AOE_HSV_UPPER", [179, 255, 255]), dtype=np.uint8)
        raw_ranges = hsv_ranges or getattr(config, "AOE_HSV_RANGES", None)
        self.hsv_ranges = []
        if raw_ranges:
            for lo, hi in raw_ranges:
                self.hsv_ranges.append((np.array(lo, dtype=np.uint8), np.array(hi, dtype=np.uint8)))
        self.min_area = min_area if min_area is not None else getattr(config, "AOE_MIN_AREA", 300)
        self.dilate_iter = dilate_iter if dilate_iter is not None else getattr(config, "AOE_DILATE_ITERATIONS", 6)
        self.safe_margin = safe_margin if safe_margin is not None else getattr(config, "AOE_SAFE_MARGIN", 50)

    def _screenshot(self):
        region = getattr(config, 'GAME_REGION', None)
        if region and len(region) == 4:
            return pyautogui.screenshot(region=region)
        return pyautogui.screenshot()

    def _get_mask(self, hsv):
        """Tao mask tu 1 hoac nhieu khoang HSV."""
        if self.hsv_ranges:
            mask = None
            for lo, hi in self.hsv_ranges:
                m = cv2.inRange(hsv, lo, hi)
                if mask is None:
                    mask = m
                else:
                    mask = cv2.bitwise_or(mask, m)
        else:
            mask = cv2.inRange(hsv, self.lower, self.upper)
        return mask

    def _preprocess_mask(self, mask):
        """Noi cac manh nho cua vong AOE lai de tao thanh khoi lien tuc."""
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=self.dilate_iter)
        return mask

    def find_threats(self):
        """Tra ve list [(cx, cy, radius, area), ...] cua cac vung AOE."""
        screenshot = self._screenshot()
        offset_x = getattr(config, 'GAME_REGION', (0, 0, 0, 0))[0]
        offset_y = getattr(config, 'GAME_REGION', (0, 0, 0, 0))[1]

        frame = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = self._get_mask(hsv)
        mask = self._preprocess_mask(mask)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        threats = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < self.min_area:
                continue
            (x, y), r = cv2.minEnclosingCircle(cnt)
            cx = int(x) + offset_x
            cy = int(y) + offset_y
            threats.append((cx, cy, int(r), area))
        return threats

    def get_threat_at(self, char_pos):
        """Tra ve diem sang gan nhan vat nhat, thuoc vung AOE du lon (loc nhieu nho)."""
        screenshot = self._screenshot()
        offset_x = getattr(config, 'GAME_REGION', (0, 0, 0, 0))[0]
        offset_y = getattr(config, 'GAME_REGION', (0, 0, 0, 0))[1]

        frame = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = self._get_mask(hsv)
        mask = self._preprocess_mask(mask)

        x = char_pos[0] - offset_x
        y = char_pos[1] - offset_y
        h, w = mask.shape[:2]
        if not (0 <= x < w and 0 <= y < h):
            return None

        # connectedComponents de loc bo tia lua/tia sang nho
        num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        valid_labels = set()
        for i in range(1, num_labels):
            if stats[i, cv2.CC_STAT_AREA] >= self.min_area:
                valid_labels.add(i)

        if not valid_labels:
            return None

        valid_mask = np.isin(labels, list(valid_labels))
        ys, xs = np.where(valid_mask)
        if len(xs) == 0:
            return None

        dists = (xs - x) ** 2 + (ys - y) ** 2
        min_idx = int(np.argmin(dists))
        closest_x = int(xs[min_idx]) + offset_x
        closest_y = int(ys[min_idx]) + offset_y
        dist = math.sqrt(float(dists[min_idx]))

        if dist < self.safe_margin:
            return (closest_x, closest_y)
        return None


class ProjectileDetector:
    """Phat hien vat the bay nhanh (projectile) huong ve phia nhan vat."""
    def __init__(self, min_area=None, max_area=None, motion_threshold=None, approach_time=None):
        self.min_area = min_area if min_area is not None else getattr(config, "PROJECTILE_MIN_AREA", 20)
        self.max_area = max_area if max_area is not None else getattr(config, "PROJECTILE_MAX_AREA", 500)
        self.motion_threshold = motion_threshold if motion_threshold is not None else getattr(config, "PROJECTILE_MOTION_THRESHOLD", 30)
        self.approach_time = approach_time if approach_time is not None else getattr(config, "PROJECTILE_APPROACH_TIME", 1.0)
        self.last_gray = None
        self.last_time = 0.0
        self.last_centers = []

    def _screenshot(self):
        region = getattr(config, 'GAME_REGION', None)
        if region and len(region) == 4:
            return pyautogui.screenshot(region=region)
        return pyautogui.screenshot()

    def _char_pos(self, game_region):
        if game_region and len(game_region) >= 4:
            return (game_region[0] + game_region[2] // 2, game_region[1] + game_region[3] // 2)
        return (0, 0)

    def detect(self, game_region=None):
        """Tra ve list vi tri cac projectile dang bay ve phia nhan vat."""
        screenshot = self._screenshot()
        offset_x = (game_region[0] if game_region and len(game_region) >= 4 else 0)
        offset_y = (game_region[1] if game_region and len(game_region) >= 4 else 0)

        gray = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2GRAY)
        now = time.time()
        threats = []

        if self.last_gray is not None and self.last_gray.shape == gray.shape:
            dt = now - self.last_time
            if dt > 0.001:
                diff = cv2.absdiff(gray, self.last_gray)
                _, mask = cv2.threshold(diff, self.motion_threshold, 255, cv2.THRESH_BINARY)
                kernel = np.ones((3, 3), np.uint8)
                mask = cv2.dilate(mask, kernel, iterations=1)

                contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                current_centers = []
                for cnt in contours:
                    area = cv2.contourArea(cnt)
                    if area < self.min_area or area > self.max_area:
                        continue
                    M = cv2.moments(cnt)
                    if M["m00"] == 0:
                        continue
                    cx = int(M["m10"] / M["m00"]) + offset_x
                    cy = int(M["m01"] / M["m00"]) + offset_y
                    current_centers.append((cx, cy))

                char_pos = self._char_pos(game_region)

                for (cx, cy) in current_centers:
                    if self.last_centers:
                        nearest, nidx = min(
                            ((p, i) for i, p in enumerate(self.last_centers)),
                            key=lambda x: math.hypot(x[0][0] - cx, x[0][1] - cy)
                        )
                        dist_to_last = math.hypot(nearest[0] - cx, nearest[1] - cy)
                        if dist_to_last < 80:
                            vx = (cx - nearest[0]) / dt
                            vy = (cy - nearest[1]) / dt
                            speed = math.hypot(vx, vy)
                            if speed > 100:
                                dx_to_char = char_pos[0] - cx
                                dy_to_char = char_pos[1] - cy
                                dist_to_char = math.hypot(dx_to_char, dy_to_char)
                                dot = vx * dx_to_char + vy * dy_to_char
                                # dot > 0 nghia la co thanh phan van toc huong ve nhan vat
                                if dot > 0 and speed > 0 and dist_to_char / speed < self.approach_time:
                                    threats.append((cx, cy))

                self.last_centers = current_centers

        self.last_gray = gray
        self.last_time = now
        return threats


class DodgeManager:
    """Quan ly kich hoat va thuc hien dodge theo dieu kien."""
    def __init__(self, key=None, cooldown=None, mode=None, threshold=None):
        self.key = (key or getattr(config, "DODGE_KEY", "")).strip().lower()
        self.cooldown = float(cooldown if cooldown is not None else getattr(config, "DODGE_COOLDOWN", 2.0))
        self.mode = (mode or getattr(config, "DODGE_MODE", "off")).lower().strip()
        self.threshold = float(threshold if threshold is not None else getattr(config, "DODGE_THRESHOLD", 250))
        self.self_radius = float(getattr(config, "AOE_SELF_RADIUS", 60))
        self.cast_window = float(getattr(config, "AOE_SELF_CAST_WINDOW", 0.5))
        self.last_dodge_time = 0.0
        self.last_cast_time = 0.0
        self.last_cast_target_pos = None
        self.avoid_pos = None
        self.aoi_detector = AoeDetector()
        self.projectile_detector = ProjectileDetector()

    def record_cast(self, target_pos=None):
        """Ghi nhan thoi diem va vi tri nhan vat vua cast ky nang."""
        self.last_cast_time = time.time()
        self.last_cast_target_pos = target_pos

    def _cooldown_ready(self):
        return time.time() - self.last_dodge_time >= self.cooldown

    def _char_pos(self, game_region):
        if game_region and len(game_region) >= 4:
            return (game_region[0] + game_region[2] // 2, game_region[1] + game_region[3] // 2)
        return (0, 0)

    def _angle_to_direction(self, angle_rad):
        """Chuyen goc thanh to hop phim w/a/s/d."""
        # goc 0 = phai (d), 90 = xuong (s), 180 = trai (a), 270 = len (w)
        angle_deg = (math.degrees(angle_rad) % 360 + 360) % 360
        if (337.5 <= angle_deg) or (angle_deg < 22.5):
            return ['d']
        if 22.5 <= angle_deg < 67.5:
            return ['s', 'd']
        if 67.5 <= angle_deg < 112.5:
            return ['s']
        if 112.5 <= angle_deg < 157.5:
            return ['s', 'a']
        if 157.5 <= angle_deg < 202.5:
            return ['a']
        if 202.5 <= angle_deg < 247.5:
            return ['w', 'a']
        if 247.5 <= angle_deg < 292.5:
            return ['w']
        return ['w', 'd']

    def _is_self_skill(self, threat_pos, char_pos):
        """Kiem tra hieu ung co phai ky nang cua minh khong: gan ban than hoac muc tieu cast + vua cast xong."""
        if time.time() - self.last_cast_time >= self.cast_window:
            return False

        if math.hypot(threat_pos[0] - char_pos[0], threat_pos[1] - char_pos[1]) < self.self_radius:
            return True

        if self.last_cast_target_pos:
            target_dist = math.hypot(threat_pos[0] - self.last_cast_target_pos[0], threat_pos[1] - self.last_cast_target_pos[1])
            if target_dist < self.self_radius:
                return True

        return False

    def _check_aoi(self, char_pos, game_region):
        """Kiem tra xem nhan vat co dang dung tren/gan AOE khong."""
        threat_pos = self.aoi_detector.get_threat_at(char_pos)
        if threat_pos and not self._is_self_skill(threat_pos, char_pos):
            self.avoid_pos = threat_pos
            return True
        return False

    def _check_projectile(self, char_pos, game_region):
        """Kiem tra projectile bay ve phia nhan vat. Tra ve True neu can dodge."""
        p_threats = self.projectile_detector.detect(game_region)
        if not p_threats:
            return False
        # Uu tien projectile gan nhat
        best = min(p_threats, key=lambda t: math.hypot(t[0] - char_pos[0], t[1] - char_pos[1]))
        self.avoid_pos = best
        return True

    def should_dodge(self, monster_pos=None, game_region=None):
        if not self.key or self.mode == "off":
            return False
        if not self._cooldown_ready():
            return False

        self.avoid_pos = None

        if self.mode == "periodic":
            return True

        char_pos = self._char_pos(game_region)

        if self.mode == "near_monster" and monster_pos and game_region and len(game_region) >= 4:
            dist = math.hypot(monster_pos[0] - char_pos[0], monster_pos[1] - char_pos[1])
            if dist < self.threshold:
                self.avoid_pos = monster_pos
                return True

        if self.mode == "aoi" and game_region and len(game_region) >= 4:
            return self._check_aoi(char_pos, game_region)

        if self.mode == "projectile" and game_region and len(game_region) >= 4:
            return self._check_projectile(char_pos, game_region)

        if self.mode == "all" and game_region and len(game_region) >= 4:
            # Uu tien projectile vi nguy hiem cap toc
            if self._check_projectile(char_pos, game_region):
                return True
            if self._check_aoi(char_pos, game_region):
                return True

        return False

    def try_dodge(self, monster_pos=None, game_region=None):
        """Thuc hien dodge neu thoa man dieu kien. Tra ve True neu da dodge."""
        if not self.should_dodge(monster_pos, game_region):
            return False

        self.last_dodge_time = time.time()
        char_pos = self._char_pos(game_region)

        # Chon huong ne
        if self.avoid_pos:
            dx = char_pos[0] - self.avoid_pos[0]
            dy = char_pos[1] - self.avoid_pos[1]
            # Neu dang dung ngay tren AOE, khong co huong ro rang -> chon ngau nhien
            if abs(dx) < 1.0 and abs(dy) < 1.0:
                keys = random.choice(config.MOVE_DIRECTIONS) if config.MOVE_DIRECTIONS else ['w']
            else:
                # dy nguoc voi man hinh: y lon hon = thap hon. Nhung ham _angle_to_direction da lay goc toa do man hinh.
                # Muon chay ra khoi AOE nen vector tu avoid -> char.
                angle = math.atan2(dy, dx)
                keys = self._angle_to_direction(angle)
        else:
            # Periodic hoac khong co muc tieu: ngau nhien
            keys = random.choice(config.MOVE_DIRECTIONS) if config.MOVE_DIRECTIONS else ['w']

        for k in keys:
            pyautogui.keyDown(k)
        pyautogui.keyDown(self.key)
        time.sleep(0.05)
        pyautogui.keyUp(self.key)
        for k in keys:
            pyautogui.keyUp(k)
        return True


class AdvancedMapTracker:
    """Theo doi trang thai map: Map Completed va Extra Content da clear chua."""
    def __init__(self, max_idle_search=None, ocr_check_interval=2.0):
        self.map_completed = False
        self.content_completed = True
        self.content_targets = getattr(config, "MAP_CONTENT_TARGETS", [])
        self.templates = self._load_content_templates()
        self.idle_steps = 0
        self.max_idle_search = max_idle_search or getattr(config, "MAX_IDLE_SEARCH", 30)
        self.ocr_available = _TESSERACT_OK
        self.last_ocr_time = 0.0
        self.ocr_check_interval = ocr_check_interval

    def _load_content_templates(self):
        """Tai icon content tu thu muc icon_content/ de so sanh tren HUD."""
        templates = {}
        targets = self.content_targets or []
        for name in targets:
            path = os.path.join("icon_content", f"{name}.webp")
            if not os.path.exists(path):
                print(f"[MAP TRACKER] Khong tim thay icon: {path}")
                continue
            try:
                pil_img = Image.open(path).convert("RGB")
                bgr = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
                templates[name] = bgr
            except Exception as e:
                print(f"[MAP TRACKER] Loi tai icon {name}: {e}")
        return templates

    def _check_content_targets(self, screenshot):
        """Kiem tra cac icon content muc tieu da co dau tich xanh chua (multi-scale)."""
        if not self.content_targets:
            return True
        if not self.templates:
            return True

        hub_bgr = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
        match_threshold = getattr(config, "MAP_CONTENT_MATCH_THRESHOLD", 0.75)
        diff_threshold = getattr(config, "MAP_CONTENT_DIFF_THRESHOLD", 30)

        # Mau xanh cua dau tich hoan thanh
        green_lower = np.array([35, 60, 100], dtype=np.uint8)
        green_upper = np.array([85, 255, 255], dtype=np.uint8)

        all_done = True
        for name, template in self.templates.items():
            h0, w0 = template.shape[:2]
            best_val = 0.0
            best_loc = (0, 0)
            best_h = best_w = 0

            # Thu nhieu scale vi icon tren HUD co the nho hon file goc
            for scale in [0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0]:
                new_w = int(w0 * scale)
                new_h = int(h0 * scale)
                if new_w > hub_bgr.shape[1] or new_h > hub_bgr.shape[0] or new_w < 8 or new_h < 8:
                    continue
                resized = cv2.resize(template, (new_w, new_h), interpolation=cv2.INTER_AREA)
                res = cv2.matchTemplate(hub_bgr, resized, cv2.TM_CCOEFF_NORMED)
                _, max_val, _, max_loc = cv2.minMaxLoc(res)
                if max_val > best_val:
                    best_val = max_val
                    best_loc = max_loc
                    best_h, best_w = new_h, new_w

            if best_val < match_threshold:
                # Khong tim thay icon nay trong hub -> co the map khong co content nay
                print(f"[MAP TRACKER] Khong tim thay icon {name} (score={best_val:.2f})")
                continue

            x, y = best_loc
            matched = hub_bgr[y:y+best_h, x:x+best_w]
            template_resized = cv2.resize(template, (best_w, best_h), interpolation=cv2.INTER_AREA)
            diff = cv2.absdiff(matched, template_resized)
            diff_hsv = cv2.cvtColor(diff, cv2.COLOR_BGR2HSV)
            green_mask = cv2.inRange(diff_hsv, green_lower, green_upper)
            green_count = cv2.countNonZero(green_mask)

            if green_count < diff_threshold:
                print(f"[MAP TRACKER] Content {name} chua xong (green={green_count}, score={best_val:.2f})")
                all_done = False
            else:
                print(f"[MAP TRACKER] Content {name} da xong (green={green_count}, score={best_val:.2f})")

        return all_done

    def check_map_complete_text(self, force=False):
        """
        Dung OCR (Tesseract) quet dong chu "Map Completed" tren HUD,
        sau do kiem tra cac icon content muc tieu.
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
            keywords = getattr(config, "MAP_COMPLETE_KEYWORDS", ["map completed"])
            for kw in keywords:
                if kw in text:
                    self.map_completed = True
                    print("[MAP TRACKER] Phat hien 'Map Completed' qua OCR!")
                    break

            # Kiem tra content neu Map Completed (hoac bat cu khi nao co the)
            if self.templates:
                self.content_completed = self._check_content_targets(screenshot)
                if self.map_completed and not self.content_completed:
                    print("[MAP TRACKER] Map Completed nhung content chua xong, tiep tuc quet.")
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
        - Map Completed (OCR) VA content muc tieu da xong
          VA khong con quai/loot xung quanh (idle_steps >= max_idle_search)
        - HOAC safety timeout (idle_steps >= max_idle_search * 3) de tranh mac ket
        """
        map_done = self.map_completed and self.content_completed
        if map_done and self.idle_steps >= self.max_idle_search:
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
        casted = False
        if not self.is_opener_done:
            opener = self.config.get("opener", [])
            if not opener:
                self.is_opener_done = True
                return False
            skill = opener[self.opener_index]
            if target_pos and skill["key"] in ['q', 'e']:
                pyautogui.moveTo(target_pos[0], target_pos[1], duration=0.05)

            print(f"-> [OPENER] Cast: {skill['name']} ({skill['key']})")
            self._cast_skill(skill)
            casted = True

            self.opener_index += 1
            if self.opener_index >= len(opener):
                self.is_opener_done = True
                print("-> [XONG OPENER] Chuyen sang Vong lap")
        else:
            loop = self.config.get("loop", [])
            if not loop:
                return False
            skill = loop[self.loop_index]
            if target_pos and skill["key"] == 'e':
                pyautogui.moveTo(target_pos[0], target_pos[1], duration=0.05)

            print(f"-> [LOOP] Cast: {skill['name']} ({skill['key']})")
            self._cast_skill(skill)
            casted = True

            self.loop_index = (self.loop_index + 1) % len(loop)
        return casted
