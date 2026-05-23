import unittest
import random
from entities import Entity, Player, Threat, SKILL_DB, BOSS_DB


class TestEntityLogic(unittest.TestCase):
    """针对基础实体类的白盒测试 / White-box tests for the base Entity class"""

    def setUp(self):
        # 每次测试前初始化一个标准实体
        self.entity = Entity("Test_Target", hp=100, attack=20, defense=5)

    def test_take_damage_normal(self):
        # 测试普通伤害计算 (受攻击20 - 护甲5 = 15点实际伤害)
        actual_dmg = self.entity.take_damage(20)
        self.assertEqual(actual_dmg, 15)
        self.assertEqual(self.entity.hp, 85)

    def test_take_damage_ignore_armor(self):
        # 测试无视护甲伤害 (受攻击20 - 护甲0 = 20点实际伤害)
        actual_dmg = self.entity.take_damage(20, ignore_armor=True)
        self.assertEqual(actual_dmg, 20)
        self.assertEqual(self.entity.hp, 80)

    def test_status_effects_corruption(self):
        # 测试数据腐败持续掉血逻辑
        self.entity.status_effects["corrupted"] = 2
        msgs = self.entity.apply_status_effects()
        self.assertEqual(self.entity.hp, 85)  # 受到 15 点固定腐败伤害
        self.assertEqual(self.entity.status_effects["corrupted"], 1)  # 层数应减1
        self.assertTrue(any("corrupted" in msg for msg in msgs))


class TestPlayerLogic(unittest.TestCase):
    """针对玩家核心逻辑的白盒测试 / White-box tests for core Player logic"""

    def setUp(self):
        self.player = Player("Test_Alex")
        self.enemy = Threat("Test_Bug", hp=100, attack=10, defense=5, threat_type="DDoS")

    def test_gain_exp_and_level_up(self):
        # 白盒路径覆盖：测试从1级升到2级的逻辑
        self.player.gain_exp(120)
        # 1级升2级需要 1*100=100 点经验。120点应该升到2级，溢出20点
        self.assertEqual(self.player.level, 2)
        self.assertEqual(self.player.exp, 20)
        # 测试属性成长是否正确 (max_hp+15, attack+3, defense+1)
        self.assertEqual(self.player.max_hp, 115)
        self.assertEqual(self.player.attack, 18)
        self.assertEqual(self.player.defense, 6)

    def test_use_item_heal(self):
        # 测试回血道具逻辑
        self.player.hp = 50  # 先把血量调低
        patch_count_before = self.player.inventory["patch"]["count"]
        msg = self.player.use_item("patch")

        self.assertEqual(self.player.hp, 80)  # 50 + 30回血 = 80
        self.assertEqual(self.player.inventory["patch"]["count"], patch_count_before - 1)
        self.assertIn("restored", msg)

    def test_use_item_empty(self):
        # 测试没有道具时的边界判定
        self.player.inventory["patch"]["count"] = 0
        msg = self.player.use_item("patch")
        self.assertIn("Insufficient", msg)

    def test_execute_skill_attack_no_crit(self):
        # 强制将暴击率设为0，测试稳定的普通攻击伤害
        self.player.crit_rate = 0.0
        # 玩家攻击15，技能倍率1.0，敌方护甲5 -> 预计造成 10 点伤害
        skill = {"name": "Test Strike", "type": "attack", "mp_cost": 5, "multiplier": 1.0}

        msg = self.player.execute_skill(skill, self.enemy)
        self.assertEqual(self.enemy.hp, 90)  # 100 - 10 = 90
        self.assertEqual(self.player.mp, 45)  # 50 - 5 = 45
        self.assertEqual(self.player.sanity, 2)  # AP 消耗1点

    def test_execute_skill_attack_with_crit(self):
        # 强制将暴击率设为100%，测试暴击伤害计算分支
        self.player.crit_rate = 1.0
        self.player.crit_dmg = 1.5
        # 玩家攻击15*1.5=22.5，敌方护甲5 -> 预计造成 17 点伤害 (由于int转换等可能略有不同，依你代码而定)
        skill = {"name": "Test Crit", "type": "attack", "mp_cost": 5, "multiplier": 1.0}

        self.player.execute_skill(skill, self.enemy)
        self.assertEqual(self.enemy.hp, 82.5)  # 100 - (15 * 1.5 - 5) = 82.5

    def test_execute_skill_insufficient_resources(self):
        # 测试算力/理智不足时的防御性编程拦截
        self.player.mp = 0
        skill = {"name": "Test", "type": "attack", "mp_cost": 5}
        msg = self.player.execute_skill(skill, self.enemy)
        self.assertIn("[Denied] Insufficient MP", msg)

        self.player.mp = 50
        self.player.sanity = 0
        msg = self.player.execute_skill(skill, self.enemy)
        self.assertIn("[Denied] Insufficient AP", msg)


class TestThreatLogic(unittest.TestCase):
    """针对敌人AI及机制的白盒测试 / White-box tests for Enemy AI and mechanics"""

    def setUp(self):
        self.player = Player("Test_Alex")

    def test_take_action_stunned(self):
        # 测试眩晕控制流分支
        enemy = Threat("Bug", hp=100, attack=10, defense=5, threat_type="None")
        enemy.status_effects["stunned"] = 1

        msg = enemy.take_action(self.player)

        # 断言玩家血量未减，且眩晕状态被清除
        self.assertEqual(self.player.hp, 100)
        self.assertNotIn("stunned", enemy.status_effects)
        self.assertIn("paralyzed", msg)

    def test_ddos_boss_mechanic(self):
        # 测试 DDoS Boss 独特的算力削减机制
        ddos = Threat("DDoS_Boss", hp=100, attack=20, defense=5, threat_type="DDoS")
        self.player.mp = 50

        # 第一回合，普通攻击 (攻击力20 * 0.5 = 10，玩家护甲5，造成5点伤害)，扣除5MP
        ddos.take_action(self.player)
        self.assertEqual(self.player.hp, 95)
        self.assertEqual(self.player.mp, 45)


if __name__ == '__main__':
    unittest.main(verbosity=2)