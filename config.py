import numpy as np

# Cau hinh vung man hinh quet Game (Left, Top, Width, Height)
# De None neu muon chup full man hinh chinh
GAME_REGION = (0, 0, 1920, 1080)  # Vi du: Man hinh chinh Full HD

# Cau hinh vung chup de doc trang thai map (HUD top-right cho "Map Complete")
# De None neu muon chup full man hinh
MAP_STATUS_REGION = None

# So buoc di khong thay quai/loot truoc khi tinh la map xong
MAX_IDLE_SEARCH = 30

# So vong lap khong thay quai truoc khi thoat khoi trang thai giao tranh
COMBAT_TIMEOUT = 5

# Cau hinh di chuyen thong minh
TURN_CHANCE = 0.3  # Xac suat doi huong (0-1)
BURST_MIN = 3      # So buoc toi thieu giu huong
BURST_MAX = 6      # So buoc toi da giu huong
UNSTUCK_THRESHOLD = 12  # So buoc idle de kich hoat thoat ket
UNSTUCK_DURATION = 1.5  # Thoi gian chay thang (giay)

# Cau hinh dodge / ne chieu
DODGE_KEY = "space"         # Phim skill di chuyen/dodge
DODGE_COOLDOWN = 2.0        # Thoi gian hoi giua 2 lan dodge (giay)
DODGE_MODE = "near_monster" # "off" | "periodic" | "near_monster" | "aoi" | "projectile" | "all"
DODGE_THRESHOLD = 250       # Khoang cach pixel den tam man hinh de kich hoat near_monster

# Cau hinh phat hien vung AOE tren dat
# Có the dung 1 cap HSV (AOE_HSV_LOWER/UPPER) hoac nhieu cap (AOE_HSV_RANGES)
# Ice: trang/cyan S thap; Fire: cam/do; Lightning: xanh/tim
AOE_HSV_LOWER = [0, 0, 120]
AOE_HSV_UPPER = [179, 255, 255]
AOE_HSV_RANGES = [
    [[0, 0, 150], [179, 80, 255]],     # Ice: trang/xanh nhat, S thap
    [[0, 80, 120], [35, 255, 255]],    # Fire: do/cam
    [[90, 80, 120], [170, 255, 255]],  # Lightning: xanh duong/tim
]
AOE_MIN_AREA = 300          # Dien tich contour toi thieu de tinh la AOE
AOE_DILATE_ITERATIONS = 6   # Noi cac manh nho cua vong AOE thanh 1 khoi
AOE_SAFE_MARGIN = 50        # Khoang cach an toan tu bien vong tron AOE
AOE_SELF_RADIUS = 60        # Vung tam qua gan nhan vat co the la ky nang cua ban
AOE_SELF_CAST_WINDOW = 0.5  # Giay: hieu ung gan nhan vat bi bo qua sau khi ban vua cast

# Tu khoa OCR nhan dien map hoan thanh
MAP_COMPLETE_KEYWORDS = ["map completed"]

# Cac icon content muon clear (ten file khong co phan mo rong trong icon_content/)
# Vi du: ["breach", "ritual"]. De trong [] neu khong quan tam content.
MAP_CONTENT_TARGETS = ["breach", "ritual"]
MAP_CONTENT_MATCH_THRESHOLD = 0.6
MAP_CONTENT_DIFF_THRESHOLD = 10  # So pixel xanh tren diff de xem nhu hoan thanh

# Cau hinh danh sach Currency uu tien nhat (Khong phan biet hoa thuong)
PRIORITY_CURRENCIES = [
    "divine", 
    "exalted", 
    "chaos", 
    "mirror",
    "gemcutter"
]

# Cau hinh HSV cho Vat pham / Vien ruong (Vi du: Mau Vang / Gold)
LOWER_LOOT_YELLOW = np.array([20, 100, 100])
UPPER_LOOT_YELLOW = np.array([30, 255, 255])

# Kich thuoc toi thieu cua chu/ruong de tranh nhieu
LOOT_SIZE_MIN = 10

# Cau hinh mau thanh mau quai dang ma Hex (mac dinh la do)
HP_HEX_COLOR = "#ff0000"

# Kich thuoc khung thanh mau quai (pixel)
HP_BAR_WIDTH_MIN, HP_BAR_WIDTH_MAX = 20, 150
HP_BAR_HEIGHT_MIN, HP_BAR_HEIGHT_MAX = 3, 15

# Cau hinh Tuong tac Chuot
LOOT_CLICK_MODE = "left"  # "left" (chuot trai) hoac "right" (chuot phai)
LOOT_CLICK_COUNT = 1      # 1 neu nhap don, 2 neu nhap dup (Double click)

# Cau hinh di chuyen
STEP_DURATION_MIN = 0.2   # Thoi gian nhich 1 buoc ngan nhat (giay)
STEP_DURATION_MAX = 0.4   # Thoi gian nhich 1 buoc dai nhat (giay)

# To hop phim di chuyen ngau nhien
MOVE_DIRECTIONS = [
    ['w'], ['s'], ['a'], ['d'],
    ['w', 'a'], ['w', 'd'], ['s', 'a'], ['s', 'd']
]

# Cau hinh Combo ky nang Phap su
SKILL_CONFIG = {
    "opener": [
        {"name": "Skill Q", "key": "q", "cast_delay": 0.2},
        {"name": "Skill E", "key": "e", "cast_delay": 0.2}
    ],
    "loop": [
        {"name": "Luot ne", "key": "space", "cast_delay": 0.3},
        {"name": "Skill E", "key": "e", "cast_delay": 0.2}
    ]
}