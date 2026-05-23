import random

# 实体基类，提供基本属性和伤害计算
# Entity base class, providing basic attributes and damage calculation
class Entity:
    # 初始化实体，设置最大生命值、攻击力、防御力和状态异常字典
    # Initialize the entity, set max HP, attack, defense, and status effects dictionary
    def __init__(self, name, hp, attack, defense):
        self.name = name
        self.max_hp = hp
        self.hp = hp
        self.attack = attack
        self.defense = defense
        self.temp_defense = 0
        self.status_effects = {}

    # 判断实体是否存活（生命值是否大于0）
    # Check if the entity is alive (HP > 0)
    def is_alive(self):
        return self.hp > 0

    # 获取当前回合的总防御力（基础防御力 + 临时防盾增益）
    # Get total defense for the current turn (base defense + temporary shield buff)
    def get_total_defense(self):
        return self.defense + self.temp_defense

    # 实体承受伤害的计算逻辑，支持“无视护甲”的特性判定
    # Calculation logic for taking damage, supports "ignore armor" property
    def take_damage(self, incoming_attack, ignore_armor=False):
        def_value = 0 if ignore_armor else self.get_total_defense()
        damage = incoming_attack - def_value
        actual_damage = max(0, damage)
        self.hp -= actual_damage
        return actual_damage

    # 结算实体的状态异常效果（例如：数据腐败造成的持续扣血）
    # Resolve status anomaly effects for the entity (e.g., continuous HP drain from data corruption)
    def apply_status_effects(self):
        messages = []
        if "corrupted" in self.status_effects:
            dmg = 15
            self.hp -= dmg
            self.status_effects["corrupted"] -= 1
            messages.append(f"[Anomaly] {self.name} is corrupted by data decay, losing {dmg} integrity!")
            if self.status_effects["corrupted"] <= 0:
                del self.status_effects["corrupted"]
                messages.append(f"[Recover] {self.name}'s data corruption status has been cleared.")
        return messages


# 玩家类，继承自 Entity 基类，包含更多专属属性（如算力MP、理智AP、背包等）
# Player class, inheriting from Entity base class, contains exclusive attributes (like MP, AP, Inventory, etc.)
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
        # [Fix 1] New game initial config is strictly limited to 3 initial skills, removed s7
        self.max_skill_slots = 3
        self.unlocked_skills = ["s1", "s2", "s3"]
        self.equipped_skills = ["s1", "s2", "s3"]

        # 【功能扩充3】增加新道具过载核心(恢复MP)
        # [Feature 3] Added new item Overclock Core (Restores MP)
        self.inventory = {
            "patch": {"name": "Emergency Patch", "count": 2, "effect": "heal", "value": 30},
            "overclock": {"name": "Overclock Core", "count": 1, "effect": "mp", "value": 25}
        }

    # 获取当前等级升级所需的最大经验值 (等级 * 100)
    # Get maximum experience required for current level to upgrade (Level * 100)
    def get_max_exp(self):
        return self.level * 100

    # 经验获取与升级逻辑，升级后会增加各项核心属性，并且全状态恢复
    # Experience gain and leveling up logic; upgrading increases core stats and fully restores status
    def gain_exp(self, amount):
        if self.level >= 30: return ["Alex has reached the maximum level (Lv.30)."]
        self.exp += amount
        messages = [f"Gained {amount} data experience."]
        while self.exp >= self.get_max_exp() and self.level < 30:
            self.exp -= self.get_max_exp()
            self.level += 1
            self.max_hp += 15
            self.hp = self.max_hp
            self.max_mp += 10
            self.mp = self.max_mp
            self.attack += 3
            self.defense += 1
            messages.append(f"*** [System Upgrade] Core architecture advanced to Lv.{self.level}! Status fully restored! ***")
            if self.level % 5 == 0:
                self.max_skill_slots += 1
                messages.append(f"*** [Hardware Expansion] Skill slots increased to {self.max_skill_slots}! ***")
        return messages

    # 每回合开始前重置理智、临时护盾，并自然回复10点MP
    # Reset AP, temp shields, and naturally restore 10 MP before each turn starts
    def reset_turn(self):
        self.sanity = self.max_sanity
        self.temp_defense = 0
        self.mp = min(self.max_mp, self.mp + 10)

    # 处理玩家使用背包内消耗品的逻辑
    # Processing logic for the player using consumables in inventory
    def use_item(self, item_key):
        """【功能扩充3】支持多种道具的动态消耗效果"""
        """[Feature 3] Supports dynamic consumption effects of various items"""
        item = self.inventory.get(item_key)
        if item and item["count"] > 0:
            item["count"] -= 1
            if item["effect"] == "heal":
                self.hp = min(self.max_hp, self.hp + item["value"])
                return f"Used {item['name']}, restored {item['value']} integrity."
            elif item["effect"] == "mp":
                self.mp = min(self.max_mp, self.mp + item["value"])
                return f"Used {item['name']}, replenished {item['value']} computing power."
        return "Insufficient reserve of the corresponding dispatch resource."

    # 核心方法：执行具体的技能效果（包含攻击、暴击、吸血、状态施加等判定）
    # Core method: Execute specific skill effects (includes attack, crit, lifesteal, status applying, etc.)
    def execute_skill(self, skill_data, enemy):
        if self.sanity <= 0: return "[Denied] Insufficient AP to execute."
        if self.mp < skill_data["mp_cost"]: return "[Denied] Insufficient MP."

        self.sanity -= 1
        self.mp -= skill_data["mp_cost"]
        s_type = skill_data["type"]
        msg = f"> Executing [{skill_data['name']}]: "

        if s_type == "attack":
            base_dmg = self.attack * skill_data.get("multiplier", 1.0) * self.buffs["next_atk_boost"]
            self.buffs["next_atk_boost"] = 1.0

            is_crit = random.random() < self.crit_rate
            if is_crit: base_dmg *= self.crit_dmg

            actual_dmg = enemy.take_damage(base_dmg, ignore_armor=skill_data.get("ignore_armor", False))

            # 【优化】将暴击的文本展示独立出来，使其更加醒目
            # [Optimization] Separate the critical hit text display to make it more prominent
            if is_crit:
                msg += f"[Core Critical] Caused {int(actual_dmg)} massive damage!"
            else:
                msg += f"Caused {int(actual_dmg)} damage!"

            if self.buffs["next_lifesteal"] > 0:
                heal = actual_dmg * self.buffs["next_lifesteal"]
                self.hp = min(self.max_hp, self.hp + heal)
                msg += f" [Lifesteal] Restored {int(heal)} HP."
                self.buffs["next_lifesteal"] = 0.0

            if "stun_chance" in skill_data and random.random() < skill_data["stun_chance"]:
                enemy.status_effects["stunned"] = 1
                msg += " >> Successfully injected sleep code! Target paralyzed for the next turn!"

        elif s_type == "buff":
            if "lifesteal" in skill_data:
                self.buffs["next_lifesteal"] = skill_data["lifesteal"]
                msg += f"Next attack gains {int(skill_data['lifesteal'] * 100)}% lifesteal."
            if "atk_boost" in skill_data:
                self.buffs["next_atk_boost"] = skill_data["atk_boost"]
                msg += f"Next attack damage increased by {int(skill_data['atk_boost'] * 100)}%."

        elif s_type == "defense":
            def_val = skill_data["def_value"] * self.buffs["next_def_boost"]
            self.temp_defense += def_val
            self.buffs["next_def_boost"] = 1.0
            msg += f"Force field generated, armor increased by {int(def_val)} this turn."

        elif s_type == "heal":
            self.hp = min(self.max_hp, self.hp + skill_data["heal_value"])
            msg += f"Underlying logic repaired, restored {skill_data['heal_value']} integrity."

        return msg


# 威胁（敌人）类，继承自 Entity
# Threat (Enemy) class, inheriting from Entity
class Threat(Entity):
    def __init__(self, name, hp, attack, defense, threat_type):
        super().__init__(name, hp, attack, defense)
        self.threat_type = threat_type
        self.turn_counter = 0

    # 敌人每回合采取的自动行动机制，包含技能触发逻辑
    # Enemy's automatic action mechanism per turn, including skill trigger logic
    def take_action(self, player):
        self.turn_counter += 1
        action_msg = ""

        if "stunned" in self.status_effects:
            self.status_effects["stunned"] -= 1
            if self.status_effects["stunned"] <= 0:
                del self.status_effects["stunned"]
            return f"{self.name} is paralyzed by sandbox isolation and skips this turn."

        if self.threat_type == 'Ransomware':
            if self.hp < (self.max_hp * 0.3):
                action_msg = f"[Ultimate Lockdown] {self.name} goes berserk!"
                dmg = player.take_damage(self.attack * 2.0)
            else:
                action_msg = f"{self.name} launched [Crypto Strike]."
                dmg = player.take_damage(self.attack)
                if random.random() < 0.2:
                    player.status_effects["corrupted"] = 3
                    action_msg += " (Injected corruption virus into Alex!)"

        elif self.threat_type == 'DDoS':
            if self.turn_counter % 3 == 0:
                return f"[Warning] {self.name} is gathering dark web traffic, preparing to burst!"
            elif self.turn_counter % 4 == 0:
                action_msg = f"[Lethal Strike] {self.name} unleashed [Traffic Avalanche]!"
                dmg = player.take_damage(self.attack * 2.0)
            else:
                action_msg = f"{self.name} launched [Ping Flood]."
                dmg = player.take_damage(self.attack * 0.5)
                player.mp = max(0, player.mp - 5)
                action_msg += " (Lost 5 MP)"

        elif self.threat_type == 'Trojan':
            if random.random() < 0.3:
                action_msg = f"[Steal] {self.name} triggered backdoor access!"
                dmg = player.take_damage(self.attack * 1.2)
                self.hp = min(self.max_hp, self.hp + dmg)
                player.mp = max(0, player.mp - 5)
                action_msg += f" (Absorbed {int(dmg)} HP and stole 5 MP)"
            else:
                action_msg = f"{self.name} launched a normal attack."
                dmg = player.take_damage(self.attack)

        return f"{action_msg} (Dealt {int(dmg)} damage)"


# ==========================================
# 更新版：包含精确数值的技能与 Boss 数据库
# Updated Version: Skills and Boss Database with precise values
# ==========================================
SKILL_DB = {
    "s1": {"name": "Basic Strike", "type": "attack", "mp_cost": 0, "multiplier": 1.0, "desc": "Standard attack routine. Deals equal damage (100% ATK)."},
    "s2": {"name": "Logic Overload", "type": "buff", "mp_cost": 15, "atk_boost": 1.5, "desc": "Charge protocol. Increases next attack damage by 50% (ATK multiplier: 1.5x)."},
    "s3": {"name": "Traffic Shield", "type": "defense", "mp_cost": 10, "def_value": 10, "desc": "Block ports. Greatly increases armor this turn (+10 DEF)."},
    "s4": {"name": "Penetration Probe", "type": "attack", "mp_cost": 20, "multiplier": 0.8, "ignore_armor": True, "desc": "Core vulnerability penetration. Deals true damage ignoring enemy armor (80% ATK)."},
    "s5": {"name": "Vampiric Worm", "type": "buff", "mp_cost": 20, "lifesteal": 0.3, "desc": "Traffic interception. Converts 30% of next attack's damage into own integrity."},
    "s6": {"name": "System Reset", "type": "heal", "mp_cost": 30, "heal_value": 40, "desc": "Underlying logic restructuring. Directly restores high integrity (+40 HP)."},
    "s7": {"name": "Sandbox Isolation", "type": "attack", "mp_cost": 20, "multiplier": 0.5, "stun_chance": 0.5, "desc": "Sandbox confinement. Deals minor damage (50% ATK), 50% chance to paralyze malicious code for 1 turn."}
}

BOSS_DB = {
    "DDoS": {
        "name_prefix": "DDoS_Botnet.Master",
        "base_hp": 120,
        "base_atk": 20,
        "base_def": 12,
        "desc": "[Burst Setup] Unleashes a devastating traffic avalanche every 4 turns (200% ATK). Normal attacks (50% ATK) deplete computing power (-5 MP).",
        "exp": 120,
        "drops": [{"id": "s6", "rate": 0.3}],
        "item_drops": [{"id": "patch", "rate": 0.5}, {"id": "overclock", "rate": 0.4}]
    },
    "Trojan": {
        "name_prefix": "Trojan.Stealth_Agent",
        "base_hp": 100,
        "base_atk": 14,
        "base_def": 4,
        "desc": "[Stealth Lifesteal] Normal attacks (100% ATK). 30% chance to trigger backdoor steal (120% ATK), converting 100% damage to own HP and stealing MP (-5 MP).",
        "exp": 80,
        "drops": [{"id": "s5", "rate": 0.4}, {"id": "s7", "rate": 0.5}],
        "item_drops": [{"id": "overclock", "rate": 0.6}]
    },
    "Ransomware": {
        "name_prefix": "Ransomware.Crypto",
        "base_hp": 100,
        "base_atk": 16,
        "base_def": 6,
        "desc": "[Berserk at Low HP] Normal attacks (100% ATK) have a 20% chance to inflict corruption virus (-15 HP/turn). Triggers ultimate lockdown (200% ATK) when HP is below 30%.",
        "exp": 150,
        "drops": [{"id": "s4", "rate": 0.5}],
        "item_drops": [{"id": "patch", "rate": 0.6}, {"id": "overclock", "rate": 0.2}]
    }
}