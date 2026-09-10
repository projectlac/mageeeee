import time
import pyautogui
import config
from bot_engine import scan_and_interact_loot, scan_monster_hp, random_step, MageComboState

pyautogui.FAILSAFE = True

def main():
    print("=" * 50)
    print("Mage Bot san sang! Dang cho 3s de chuyen vao Game...")
    print("Luu y: Day chuot vao goc tren-trai man hinh de DUNG KHAN CAP.")
    print("=" * 50)
    time.sleep(3)

    combo = MageComboState(config.SKILL_CONFIG)
    
    # Bat dau map moi
    combo.reset_map()

    while True:
        # 1. UU TIEN CAO NHAT: Tim va danh quai
        monster_pos = scan_monster_hp()

        if monster_pos:
            print(f"Phat hien quai tai {monster_pos}")
            combo.cast_next_skill(target_pos=monster_pos)
            continue # Danh xong thi quay lai vong lap quet quai tiep
            
        # 2. UU TIEN THU 2: An toan roi thi tim Ruong va Do
        has_loot = scan_and_interact_loot()
        
        if has_loot:
            # Nhat xong 1 mon/mo ruong thi tiep tuc vong lap de quet xem con do rot ra khong
            continue 

        # 3. UU TIEN CUOI CUNG: Khong quai, khong do -> Di chuyen Ziczac tim vung moi
        random_step()
        time.sleep(0.1)

if __name__ == '__main__':
    main()