# entities.py
import random


class Entity:
    """所有角色的基类"""

    def __init__(self, name, hp, attack, defense):
        self.name = name
        self.max_hp = hp
        self.hp = hp
        self.attack = attack
        self.defense = defense
        self.temp_defense = 0  # 临时防御加成
        self.status_effects = {}  # 存放状态异常

    def is_alive(self):
        return self.hp > 0

    def get_total_defense(self):
        return self.defense + self.temp_defense

    def take_damage(self, incoming_attack):
        """处理受伤逻辑"""
        damage = incoming_attack - self.get_total_defense()
        actual_damage = max(0, damage)
        self.hp -= actual_damage
        return actual_damage

    def apply_status_effects(self):
        """在回合开始时结算状态异常"""
        messages = []
        if "corrupted" in self.status_effects:
            self.hp -= 5
            self.status_effects["corrupted"] -= 1
            messages.append(f"[异常] {self.name} 受到数据腐败影响，损失 5 点完整度！")
            if self.status_effects["corrupted"] <= 0:
                del self.status_effects["corrupted"]
                messages.append(f"[恢复] {self.name} 的数据腐败状态已消除。")

        return messages


class Player(Entity):
    """玩家类，包含技能库与背包系统"""

    def __init__(self, name="MediShield AI", hp=100, mp=50, attack=15, defense=5):
        super().__init__(name, hp, attack, defense)
        self.max_mp = mp
        self.mp = mp

        # 技能库字典
        self.skills = {
            "1": {"name": "追踪查杀", "mp_cost": 0, "desc": "基础攻击"},
            "2": {"name": "流量过滤", "mp_cost": 0, "desc": "临时加防，恢复10 MP"},
            "3": {"name": "沙箱隔离", "mp_cost": 20, "desc": "小额伤害，有几率瘫痪敌人1回合"}
        }
        self.next_skill_key = 4

        # 消耗品背包
        self.inventory = {
            "patch": {"name": "修复补丁", "count": 2, "effect": "heal", "value": 30},
            "overclock": {"name": "超频药剂", "count": 1, "effect": "mp_restore", "value": 40}
        }

    def display_skills(self):
        """【修复】显示玩家当前可用的技能菜单"""
        print("\n可用协议指令:")
        for key, skill in self.skills.items():
            print(f"  {key}. {skill['name']} (消耗 MP: {skill['mp_cost']}) - {skill['desc']}")

    def use_item(self, item_key):
        """使用道具逻辑"""
        item = self.inventory.get(item_key)
        if item and item["count"] > 0:
            item["count"] -= 1
            if item["effect"] == "heal":
                self.hp = min(self.max_hp, self.hp + item["value"])
                return f"使用了 {item['name']}，恢复了 {item['value']} 点完整度。"
            elif item["effect"] == "mp_restore":
                self.mp = min(self.max_mp, self.mp + item["value"])
                return f"使用了 {item['name']}，恢复了 {item['value']} 点算力。"
        return "道具不足或无效！"


class Threat(Entity):
    """敌人类，包含 AI 行为决策"""

    def __init__(self, name, hp, attack, defense, threat_type):
        super().__init__(name, hp, attack, defense)
        self.threat_type = threat_type
        self.turn_counter = 0

    def take_action(self, player):
        """敌方 AI 决策树，返回行为描述和造成的伤害"""
        self.turn_counter += 1
        action_msg = ""

        # 检查是否瘫痪
        if "stunned" in self.status_effects:
            self.status_effects["stunned"] -= 1
            if self.status_effects["stunned"] <= 0:
                del self.status_effects["stunned"]
            return f"{self.name} 被沙箱隔离，本回合无法行动！"

        # 勒索软件逻辑：残血狂暴 + 附加异常状态
        if self.threat_type == 'Ransomware':
            if self.hp < (self.max_hp * 0.3):
                action_msg = f"[警告] {self.name} 触发终极锁定！"
                dmg = player.take_damage(self.attack * 2.5)
            else:
                action_msg = f"{self.name} 发动了 [加密重击]！"
                dmg = player.take_damage(self.attack)
                # 20% 几率附加腐败状态
                if random.random() < 0.2:
                    player.status_effects["corrupted"] = 3
                    action_msg += " 并注入了腐败病毒！"

        # DDoS 逻辑：蓄力爆发
        elif self.threat_type == 'DDoS':
            if self.turn_counter % 3 == 0:
                return f"[警告] {self.name} 正在汇聚流量，准备爆发！"
            elif self.turn_counter % 4 == 0:
                action_msg = f"[致命打击] {self.name} 释放了 [流量雪崩]！"
                dmg = player.take_damage(self.attack * 3)
            else:
                action_msg = f"{self.name} 发动了 [Ping 洪流]。"
                dmg = player.take_damage(self.attack * 0.5)
                player.mp = max(0, player.mp - 5)
                action_msg += " (丢失 5 点算力)"
        else:
            action_msg = f"{self.name} 发起普通攻击。"
            dmg = player.take_damage(self.attack)

        return f"{action_msg} (造成 {dmg} 点破坏)"