import time
import pyautogui
import config
from bot_engine import AdvancedMapTracker, random_step, scan_monster_hp, scan_priority_loot_direct, MageComboState

pyautogui.FAILSAFE = True

def main():
    print("=" * 50)
    print("Mage Bot san sang! Dang cho 3s de chuyen vao Game...")
    print("Luu y: Day chuot vao goc tren-trai man hinh de DUNG KHAN CAP.")
    print("=" * 50)
    time.sleep(3)

    combo = MageComboState(config.SKILL_CONFIG)
    tracker = AdvancedMapTracker()
    combo.reset_map()
    combat_timeout = getattr(config, "COMBAT_TIMEOUT", 5)
    in_combat = False
    combat_idle = 0
    last_target_pos = None

    while True:
        tracker.check_map_complete_text()
        if tracker.should_exit_map():
            print("Map hoan thanh. Dung bot.")
            break

        monster_pos = scan_monster_hp()
        has_loot = scan_priority_loot_direct()
        tracker.update_idle(monster_pos, has_loot)

        if monster_pos:
            last_target_pos = monster_pos
            if not in_combat:
                in_combat = True
                combat_idle = 0
                print(f"Phat hien quai moi tai {monster_pos}")
                combo.reset_map()
                combo.cast_next_skill(target_pos=monster_pos)
            else:
                print(f"Quai van con tai {monster_pos}")
                combo.cast_next_skill(target_pos=monster_pos)
            continue

        if in_combat:
            combat_idle += 1
            if combat_idle >= combat_timeout:
                in_combat = False
                print("Het quai, chuyen sang loot")
            else:
                combo.cast_next_skill(target_pos=last_target_pos)

        if not in_combat:
            if has_loot:
                print("Da nhat do uu tien")
            random_step()

        time.sleep(0.1)

if __name__ == '__main__':
    main()