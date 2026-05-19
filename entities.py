import random
import math


class Entity:
    def __init__(self, name, hp, attack, defense):
        self.name = name
        self.max_hp = hp
        self.hp = hp
        self.attack = attack
        self.defense = defense
        self.temp_defense = 0
        self.status_effects = {}

    def is_alive(self):
        return self.hp > 0

    def get_total_defense(self):
        return self.defense + self.temp_defense

    def take_damage(self, incoming_attack, ignore_armor=False):
        """新增破甲逻辑"""
        def_value = 0 if ignore_armor else self.get_total_defense()
        damage = incoming_attack - def_value
        actual_damage = max(0, damage)
        self.hp -= actual_damage
        return actual_damage


class Player(Entity):
    def __init__(self, name="Alex (MediShield AI)"):
        super().__init__(name, hp=100, attack=15, defense=5)
        # RPG 养成属性
        self.level = 1
        self.exp = 0
        self.max_mp = 50
        self.mp = 50
        self.max_sanity = 3
        self.sanity = 3

        # 战斗进阶属性
        self.crit_rate = 0.10  # 10% 初始暴击率
        self.crit_dmg = 1.5  # 150% 暴击伤害
        self.buffs = {  # 增益状态机
            "next_lifesteal": 0.0,
            "next_def_boost": 1.0,
            "next_atk_boost": 1.0
        }

        # 技能与装备系统
        self.max_skill_slots = 3
        self.unlocked_skills = ["s1", "s2", "s3"]  # 拥有技能库的 ID
        self.equipped_skills = ["s1", "s2", "s3"]  # 当前装配的技能 ID

        self.inventory = {"patch": {"name": "应急补丁", "count": 2, "effect": "heal", "value": 30}}

    def get_max_exp(self):
        """计算升级所需经验 (等级 * 100)"""
        return self.level * 100

    def gain_exp(self, amount):
        """处理经验获取与升级逻辑"""
        if self.level >= 30: return ["Alex 已达到最高等级 (Lv.30)。"]

        self.exp += amount
        messages = [f"获得 {amount} 点数据经验。"]

        while self.exp >= self.get_max_exp() and self.level < 30:
            self.exp -= self.get_max_exp()
            self.level += 1
            # 升级成长数值
            self.max_hp += 15
            self.hp = self.max_hp
            self.max_mp += 10
            self.mp = self.max_mp
            self.attack += 3
            self.defense += 1
            messages.append(f"*** [系统升级] 核心架构跃迁至 Lv.{self.level}！状态已全满！ ***")

            # 每 5 级增加一个技能槽
            if self.level % 5 == 0:
                self.max_skill_slots += 1
                messages.append(f"*** [硬件扩展] 技能插槽增加至 {self.max_skill_slots} 个！ ***")

        return messages

    def reset_turn(self):
        """每回合开始时重置理智和临时防御"""
        self.sanity = self.max_sanity
        self.temp_defense = 0

    def execute_skill(self, skill_data, enemy):
        """复杂技能执行逻辑中心"""
        if self.sanity <= 0: return "[拒绝] 理智不足，无法执行。"
        if self.mp < skill_data["mp_cost"]: return "[拒绝] 算力不足。"

        self.sanity -= 1
        self.mp -= skill_data["mp_cost"]
        s_type = skill_data["type"]
        msg = f"> 执行 [{skill_data['name']}]： "

        # 1. 攻击类技能
        if s_type == "attack":
            base_dmg = self.attack * skill_data.get("multiplier", 1.0) * self.buffs["next_atk_boost"]
            self.buffs["next_atk_boost"] = 1.0  # 消耗掉攻击增益

            # 计算暴击
            is_crit = random.random() < self.crit_rate
            if is_crit: base_dmg *= self.crit_dmg

            # 计算伤害 (处理破甲)
            actual_dmg = enemy.take_damage(base_dmg, ignore_armor=skill_data.get("ignore_armor", False))
            msg += f"造成 {int(actual_dmg)} 点破坏！"
            if is_crit: msg += " (暴击！)"

            # 计算吸血
            if self.buffs["next_lifesteal"] > 0:
                heal = actual_dmg * self.buffs["next_lifesteal"]
                self.hp = min(self.max_hp, self.hp + heal)
                msg += f" [吸血机制] 恢复 {int(heal)} HP。"
                self.buffs["next_lifesteal"] = 0.0  # 消耗掉吸血增益

        # 2. 增益类技能 (Buffs)
        elif s_type == "buff":
            if "lifesteal" in skill_data:
                self.buffs["next_lifesteal"] = skill_data["lifesteal"]
                msg += f"下次攻击将附带 {int(skill_data['lifesteal'] * 100)}% 吸血效果。"
            if "atk_boost" in skill_data:
                self.buffs["next_atk_boost"] = skill_data["atk_boost"]
                msg += f"下次攻击伤害提升 {int(skill_data['atk_boost'] * 100)}%。"

        # 3. 防御类技能
        elif s_type == "defense":
            def_val = skill_data["def_value"] * self.buffs["next_def_boost"]
            self.temp_defense += def_val
            self.buffs["next_def_boost"] = 1.0
            msg += f"生成力场，本回合护甲提升 {int(def_val)}。"

        # 4. 治疗类技能
        elif s_type == "heal":
            heal_val = skill_data["heal_value"]
            self.hp = min(self.max_hp, self.hp + heal_val)
            msg += f"修复底层逻辑，恢复 {heal_val} 完整度。"

        return msg


# 全局所有可用技能的数据库
SKILL_DB = {
    "s1": {"name": "普通查杀", "type": "attack", "mp_cost": 0, "multiplier": 1.0, "desc": "基础物理攻击"},
    "s2": {"name": "逻辑过载", "type": "buff", "mp_cost": 15, "atk_boost": 1.5, "desc": "使下一次攻击伤害增加50%"},
    "s3": {"name": "流量护盾", "type": "defense", "mp_cost": 10, "def_value": 15, "desc": "本回合大幅提升护甲"},
    "s4": {"name": "穿透探针", "type": "attack", "mp_cost": 20, "multiplier": 0.8, "ignore_armor": True,
           "desc": "无视敌方护甲的真实伤害"},
    "s5": {"name": "吸血蠕虫", "type": "buff", "mp_cost": 25, "lifesteal": 0.5,
           "desc": "使下一次攻击造成伤害的50%转化为自身HP"},
    "s6": {"name": "系统重置", "type": "heal", "mp_cost": 30, "heal_value": 40, "desc": "恢复大量生命值"}
}

# Boss 掉落池与经验设定
BOSS_DB = {
    "DDoS": {"exp": 120, "drops": [{"id": "s3", "rate": 0.5}, {"id": "s6", "rate": 0.2}]},
    "Trojan": {"exp": 80, "drops": [{"id": "s5", "rate": 0.4}]},
    "Ransomware": {"exp": 150, "drops": [{"id": "s2", "rate": 0.6}, {"id": "s4", "rate": 0.3}]}
}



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