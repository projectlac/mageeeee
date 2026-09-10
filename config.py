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

# Tu khoa OCR nhan dien map hoan thanh
MAP_COMPLETE_KEYWORDS = ["map complete", "map completed"]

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