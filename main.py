import time
import pyautogui
import config
from bot_engine import scan_and_interact_loot, scan_monster_hp, random_step, MageComboState

pyautogui.FAILSAFE = True

def main():
    print("=" * 50)
    print("Mage Bot sẵn sàng! Đang chờ 3s để chuyển vào Game...")
    print("Lưu ý: Đẩy chuột vào góc trên-trái màn hình để DỪNG KHẨN CẤP.")
    print("=" * 50)
    time.sleep(3)

    combo = MageComboState(config.SKILL_CONFIG)
    
    # Bắt đầu map mới
    combo.reset_map()

    while True:
        # 1. ƯU TIÊN CAO NHẤT: Tìm và đánh quái
        monster_pos = scan_monster_hp()

        if monster_pos:
            print(f"Phát hiện quái tại {monster_pos}")
            combo.cast_next_skill(target_pos=monster_pos)
            continue # Đánh xong thì quay lại vòng lặp quét quái tiếp
            
        # 2. ƯU TIÊN THỨ 2: An toàn rồi thì tìm Rương và Đồ
        has_loot = scan_and_interact_loot()
        
        if has_loot:
            # Nhặt xong 1 món/mở rương thì tiếp tục vòng lặp để quét xem còn đồ rớt ra không
            continue 

        # 3. ƯU TIÊN CUỐI CÙNG: Không quái, không đồ -> Di chuyển Ziczac tìm vùng mới
        random_step()
        time.sleep(0.1)

if __name__ == '__main__':
    main()