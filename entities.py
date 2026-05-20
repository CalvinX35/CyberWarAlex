import random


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
        def_value = 0 if ignore_armor else self.get_total_defense()
        damage = incoming_attack - def_value
        actual_damage = max(0, damage)
        self.hp -= actual_damage
        return actual_damage

    def apply_status_effects(self):
        messages = []
        if "corrupted" in self.status_effects:
            dmg = 15
            self.hp -= dmg
            self.status_effects["corrupted"] -= 1
            messages.append(f"[异常] {self.name} 遭到数据腐败侵蚀，流失 {dmg} 点完整度！")
            if self.status_effects["corrupted"] <= 0:
                del self.status_effects["corrupted"]
                messages.append(f"[恢复] {self.name} 的数据腐败状态已消除。")
        return messages


class Player(Entity):
    def __init__(self, name="Alex (MediShield AI)"):
        super().__init__(name, hp=100, attack=15, defense=5)
        self.level = 1
        self.exp = 0
        self.max_mp = 50
        self.mp = 50
        self.max_sanity = 3
        self.sanity = 3
        self.crit_rate = 0.10
        self.crit_dmg = 1.5
        self.buffs = {"next_lifesteal": 0.0, "next_def_boost": 1.0, "next_atk_boost": 1.0}

        # 【修复要点1】新游戏初始配置严格限定为初始3技能，移除s7
        self.max_skill_slots = 3
        self.unlocked_skills = ["s1", "s2", "s3"]
        self.equipped_skills = ["s1", "s2", "s3"]

        # 【功能扩充3】增加新道具过载核心(恢复MP)
        self.inventory = {
            "patch": {"name": "应急补丁", "count": 2, "effect": "heal", "value": 30},
            "overclock": {"name": "过载核心", "count": 1, "effect": "mp", "value": 25}
        }

    def get_max_exp(self):
        return self.level * 100

    def gain_exp(self, amount):
        if self.level >= 30: return ["Alex 已达到最高等级 (Lv.30)。"]
        self.exp += amount
        messages = [f"获得 {amount} 点数据经验。"]
        while self.exp >= self.get_max_exp() and self.level < 30:
            self.exp -= self.get_max_exp()
            self.level += 1
            self.max_hp += 15
            self.hp = self.max_hp
            self.max_mp += 10
            self.mp = self.max_mp
            self.attack += 3
            self.defense += 1
            messages.append(f"*** [系统升级] 核心架构跃迁至 Lv.{self.level}！状态已全满！ ***")
            if self.level % 5 == 0:
                self.max_skill_slots += 1
                messages.append(f"*** [硬件扩展] 技能插槽增加至 {self.max_skill_slots} 个！ ***")
        return messages

    def reset_turn(self):
        self.sanity = self.max_sanity
        self.temp_defense = 0

    def use_item(self, item_key):
        """【功能扩充3】支持多种道具的动态消耗效果"""
        item = self.inventory.get(item_key)
        if item and item["count"] > 0:
            item["count"] -= 1
            if item["effect"] == "heal":
                self.hp = min(self.max_hp, self.hp + item["value"])
                return f"使用 {item['name']}，恢复 {item['value']} 点完整度。"
            elif item["effect"] == "mp":
                self.mp = min(self.max_mp, self.mp + item["value"])
                return f"使用 {item['name']}，补充 {item['value']} 点算力值。"
        return "对应调度资源储备不足。"

    def execute_skill(self, skill_data, enemy):
        if self.sanity <= 0: return "[拒绝] 理智不足，无法执行。"
        if self.mp < skill_data["mp_cost"]: return "[拒绝] 算力不足。"

        self.sanity -= 1
        self.mp -= skill_data["mp_cost"]
        s_type = skill_data["type"]
        msg = f"> 执行 [{skill_data['name']}]： "

        if s_type == "attack":
            base_dmg = self.attack * skill_data.get("multiplier", 1.0) * self.buffs["next_atk_boost"]
            self.buffs["next_atk_boost"] = 1.0

            is_crit = random.random() < self.crit_rate
            if is_crit: base_dmg *= self.crit_dmg

            actual_dmg = enemy.take_damage(base_dmg, ignore_armor=skill_data.get("ignore_armor", False))

            # 【优化】将暴击的文本展示独立出来，使其更加醒目
            if is_crit:
                msg += f"[核心暴击] 造成 {int(actual_dmg)} 点巨额破坏！"
            else:
                msg += f"造成 {int(actual_dmg)} 点破坏！"

            if self.buffs["next_lifesteal"] > 0:
                heal = actual_dmg * self.buffs["next_lifesteal"]
                self.hp = min(self.max_hp, self.hp + heal)
                msg += f" [吸血] 恢复 {int(heal)} HP。"
                self.buffs["next_lifesteal"] = 0.0

            if "stun_chance" in skill_data and random.random() < skill_data["stun_chance"]:
                enemy.status_effects["stunned"] = 1
                msg += " >> 成功注入休眠代码！目标下一回合瘫痪！"

        elif s_type == "buff":
            if "lifesteal" in skill_data:
                self.buffs["next_lifesteal"] = skill_data["lifesteal"]
                msg += f"下次攻击附带 {int(skill_data['lifesteal'] * 100)}% 吸血。"
            if "atk_boost" in skill_data:
                self.buffs["next_atk_boost"] = skill_data["atk_boost"]
                msg += f"下次攻击伤害提升 {int(skill_data['atk_boost'] * 100)}%。"

        elif s_type == "defense":
            def_val = skill_data["def_value"] * self.buffs["next_def_boost"]
            self.temp_defense += def_val
            self.buffs["next_def_boost"] = 1.0
            msg += f"生成力场，本回合护甲提升 {int(def_val)}。"

        elif s_type == "heal":
            self.hp = min(self.max_hp, self.hp + skill_data["heal_value"])
            msg += f"修复底层逻辑，恢复 {skill_data['heal_value']} 完整度。"

        return msg


class Threat(Entity):
    def __init__(self, name, hp, attack, defense, threat_type):
        super().__init__(name, hp, attack, defense)
        self.threat_type = threat_type
        self.turn_counter = 0

    def take_action(self, player):
        self.turn_counter += 1
        action_msg = ""

        if "stunned" in self.status_effects:
            self.status_effects["stunned"] -= 1
            if self.status_effects["stunned"] <= 0:
                del self.status_effects["stunned"]
            return f"{self.name} 被沙箱隔离逻辑困住，本回合无法行动！"

        if self.threat_type == 'Ransomware':
            if self.hp < (self.max_hp * 0.3):
                action_msg = f"[终极锁定] {self.name} 触发狂暴！"
                dmg = player.take_damage(self.attack * 2.0)
            else:
                action_msg = f"{self.name} 发动 [加密重击]。"
                dmg = player.take_damage(self.attack)
                if random.random() < 0.2:
                    player.status_effects["corrupted"] = 3
                    action_msg += " (向Alex注入了腐败病毒！)"

        elif self.threat_type == 'DDoS':
            if self.turn_counter % 3 == 0:
                return f"[警告] {self.name} 正在汇聚暗网流量，准备爆发！"
            elif self.turn_counter % 4 == 0:
                action_msg = f"[致命打击] {self.name} 释放了 [流量雪崩]！"
                dmg = player.take_damage(self.attack * 2.0)
            else:
                action_msg = f"{self.name} 发动 [Ping 洪流]。"
                dmg = player.take_damage(self.attack * 0.5)
                player.mp = max(0, player.mp - 5)
                action_msg += " (丢失 5 点算力)"

        elif self.threat_type == 'Trojan':
            if random.random() < 0.3:
                action_msg = f"[窃取] {self.name} 触发了后门权限！"
                dmg = player.take_damage(self.attack * 1.2)
                self.hp = min(self.max_hp, self.hp + dmg)
                player.mp = max(0, player.mp - 5)
                action_msg += f" (吸取了 {int(dmg)} HP 并偷走 5 MP)"
            else:
                action_msg = f"{self.name} 发起常规攻击。"
                dmg = player.take_damage(self.attack)

        return f"{action_msg} (造成 {int(dmg)} 点破坏)"


# ==========================================
# 更新版：包含精确数值的技能与 Boss 数据库
# ==========================================
SKILL_DB = {
    "s1": {"name": "普通查杀", "type": "attack", "mp_cost": 0, "multiplier": 1.0, "desc": "基础反制流。造成等量破坏 (100% ATK)。"},
    "s2": {"name": "逻辑过载", "type": "buff", "mp_cost": 15, "atk_boost": 1.5, "desc": "蓄能协议。使下一次反制伤害增加50% (ATK倍率: 1.5x)。"},
    "s3": {"name": "流量护盾", "type": "defense", "mp_cost": 10, "def_value": 10, "desc": "封锁端口。本回合大幅提升额外护甲 (+10 DEF)。"},
    "s4": {"name": "穿透探针", "type": "attack", "mp_cost": 20, "multiplier": 0.8, "ignore_armor": True, "desc": "核心漏洞贯穿。造成无视敌方护甲的真实伤害 (80% ATK)。"},
    "s5": {"name": "吸血蠕虫", "type": "buff", "mp_cost": 20, "lifesteal": 0.3, "desc": "流量截留。使下一次反制所造成破坏的30%转化为自身完整度。"},
    "s6": {"name": "系统重置", "type": "heal", "mp_cost": 30, "heal_value": 40, "desc": "底层逻辑重构。直接修复高额完整度 (+40 HP)。"},
    "s7": {"name": "沙箱隔离", "type": "attack", "mp_cost": 20, "multiplier": 0.5, "stun_chance": 0.5, "desc": "沙箱囚禁。造成微量伤害 (50% ATK)，50%几率迫使恶意代码瘫痪1回合。"}
}

# ==========================================
# 更新版：数据驱动的 Boss 数据库
# ==========================================
BOSS_DB = {
    "DDoS": {
        "name_prefix": "DDoS_Botnet.Master",
        "base_hp": 120,
        "base_atk": 20,
        "base_def": 12,
        "desc": "【蓄力爆发】每4回合发动一次毁灭性的流量雪崩 (200% ATK)。平时攻击 (50% ATK) 会削减你的算力 (-5 MP)。",
        "exp": 120,
        "drops": [{"id": "s6", "rate": 0.3}],
        "item_drops": [{"id": "patch", "rate": 0.5}, {"id": "overclock", "rate": 0.4}]
    },
    "Trojan": {
        "name_prefix": "Trojan.Stealth_Agent",
        "base_hp": 100,
        "base_atk": 14,
        "base_def": 4,
        "desc": "【隐蔽吸血】常规攻击 (100% ATK)。30%几率触发后门窃取 (120% ATK)，将伤害100%转化为自身HP，并偷取算力 (-5 MP)。",
        "exp": 80,
        "drops": [{"id": "s5", "rate": 0.4}, {"id": "s7", "rate": 0.5}],
        "item_drops": [{"id": "overclock", "rate": 0.6}]
    },
    "Ransomware": {
        "name_prefix": "Ransomware.Crypto",
        "base_hp": 100,
        "base_atk": 16,
        "base_def": 6,
        "desc": "【残血狂暴】平时攻击 (100% ATK) 有20%几率附加腐败病毒 (每回合-15HP)。HP低于30%时触发终极锁定 (200% ATK)。",
        "exp": 150,
        "drops": [{"id": "s4", "rate": 0.5}],
        "item_drops": [{"id": "patch", "rate": 0.6}, {"id": "overclock", "rate": 0.2}]
    }
}