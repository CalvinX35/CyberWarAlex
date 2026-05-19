# main.py
from engine import GameEngine
from entities import Entity, Player


def run_advanced_tests():
    """【Testing要求】自动化单元测试"""
    print("\n[开始执行自动化测试]")

    dummy = Entity("Test", hp=100, attack=10, defense=20)
    dummy.take_damage(15)
    assert dummy.hp == 100, "测试失败：防御大于攻击时，不应造成伤害。"
    print(" - 核心伤害逻辑: Pass")

    test_player = Player()
    test_player.status_effects["corrupted"] = 2
    test_player.apply_status_effects()
    assert test_player.hp == 95, "测试失败：腐败状态未造成预期伤害。"
    assert test_player.status_effects["corrupted"] == 1, "测试失败：回合数未正确扣减。"
    test_player.apply_status_effects()
    assert "corrupted" not in test_player.status_effects, "测试失败：异常状态结束后未被清除。"
    print(" - 异常状态系统: Pass")

    test_player.inventory["patch"]["count"] = 0
    test_player.use_item("patch")
    assert test_player.hp == 90, "测试失败：数量为0时道具仍被消耗生效。"
    print(" - 道具边界控制: Pass")

    print("[所有测试通过！]\n")


if __name__ == "__main__":
    print("=" * 40)
    print("   MediShield AI - 终端防御系统 v1.0")
    print("=" * 40)
    print(" 1. 开始新游戏 (New Game)")
    print(" 2. 继续防御进度 (Continue)")
    print(" 3. 运行底层代码测试 (Run Tests)")
    print("=" * 40)

    choice = input("请选择指令 (1/2/3): ").strip()

    if choice == '3':
        run_advanced_tests()
    elif choice == '2':
        game = GameEngine()
        # 尝试读取存档，如果成功则继续，失败则自动转为新游戏
        game.load_game()
        game.run()
    else:
        game = GameEngine()
        # 如果玩家选择新游戏，但存在旧存档，可以在此处提示或直接覆盖
        print("\n[系统] 正在初始化全新防御矩阵...")
        game.run()