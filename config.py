import numpy as np

# Cấu hình vùng màn hình quét Game (Left, Top, Width, Height)
# Để None nếu muốn chụp full màn hình chính
GAME_REGION = (0, 0, 1920, 1080)  # Ví dụ: Màn hình chính Full HD

# Cấu hình danh sách Currency ưu tiên nhặt (Không phân biệt hoa thường)
PRIORITY_CURRENCIES = [
    "divine", 
    "exalted", 
    "chaos", 
    "mirror",
    "gemcutter"
]

# Cấu hình HSV cho Vật phẩm / Viền rương (Ví dụ: Màu Vàng / Gold)
LOWER_LOOT_YELLOW = np.array([20, 100, 100])
UPPER_LOOT_YELLOW = np.array([30, 255, 255])

# Kích thước tối thiểu của chữ/rương để tránh nhiễu
LOOT_SIZE_MIN = 10

# Cấu hình màu thanh máu quái dạng mã Hex (mặc định là đỏ)
HP_HEX_COLOR = "#ff0000"

# Kích thước khung thanh máu quái (pixel)
HP_BAR_WIDTH_MIN, HP_BAR_WIDTH_MAX = 20, 150
HP_BAR_HEIGHT_MIN, HP_BAR_HEIGHT_MAX = 3, 15

# Cấu hình Tương tác Chuột
LOOT_CLICK_MODE = "left"  # "left" (chuột trái) hoặc "right" (chuột phải)
LOOT_CLICK_COUNT = 1      # 1 nếu nhấp đơn, 2 nếu nhấp đúp (Double click)

# Cấu hình di chuyển
STEP_DURATION_MIN = 0.2   # Thời gian nhích 1 bước ngắn nhất (giây)
STEP_DURATION_MAX = 0.4   # Thời gian nhích 1 bước dài nhất (giây)

# Tổ hợp phím di chuyển ngẫu nhiên
MOVE_DIRECTIONS = [
    ['w'], ['s'], ['a'], ['d'],
    ['w', 'a'], ['w', 'd'], ['s', 'a'], ['s', 'd']
]

# Cấu hình Combo kỹ năng Pháp sư
SKILL_CONFIG = {
    "opener": [
        {"name": "Skill Q", "key": "q", "cast_delay": 0.2},
        {"name": "Skill E", "key": "e", "cast_delay": 0.2}
    ],
    "loop": [
        {"name": "Lướt né", "key": "space", "cast_delay": 0.3},
        {"name": "Skill E", "key": "e", "cast_delay": 0.2}
    ]
}