# engine.py
import csv
import os
import random
import json  # 【新增】引入 json 模块用于结构化存档
from datetime import datetime
from entities import Player, Threat


class GameEngine:
    def __init__(self):
        self.player = Player()
        self.level = 1
        self.db_file = "threat_database.csv"
        self.log_file = "incident_logs.txt"
        self.save_file = "savegame.json"  # 【新增】存档文件路径
        self.base_threats = []

    def setup_files(self):
        """【File I/O】初始化必要的文件"""
        if not os.path.exists(self.db_file):
            with open(self.db_file, mode='w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(['Name', 'HP', 'Attack', 'Defense', 'Type'])
                writer.writerow(['Trojan.Stealth', '40', '12', '2', 'Trojan'])
                writer.writerow(['Ransomware.Crypto', '60', '18', '5', 'Ransomware'])
                writer.writerow(['DDoS_Botnet', '90', '8', '10', 'DDoS'])

        with open(self.db_file, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                self.base_threats.append(row)

    def write_log(self, result):
        """【File I/O】记录最终成绩"""
        with open(self.log_file, mode='a', encoding='utf-8') as file:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            file.write(f"[{timestamp}] Reached Wave: {self.level} - Result: {result}\n")

    # ==========================================
    # 【新增功能】存档与读档机制 (File I/O)
    # ==========================================
    def save_game(self):
        """将当前游戏进度序列化并保存为 JSON 文件"""
        save_data = {
            "level": self.level,
            "player_hp": self.player.hp,
            "player_mp": self.player.mp,
            "inventory": self.player.inventory
        }
        with open(self.save_file, "w", encoding='utf-8') as file:
            json.dump(save_data, file, indent=4)  # indent=4 让存档文件格式易读
        print(f"\n[系统] 进度已自动保存 (当前波次: {self.level})。")

    def load_game(self):
        """读取 JSON 存档文件并覆盖当前状态"""
        if not os.path.exists(self.save_file):
            print("\n[系统] 未找到存档文件，将直接开始新游戏。")
            return False

        try:
            with open(self.save_file, "r", encoding='utf-8') as file:
                save_data = json.load(file)

            self.level = save_data["level"]
            self.player.hp = save_data["player_hp"]
            self.player.mp = save_data["player_mp"]
            self.player.inventory = save_data["inventory"]
            print(f"\n[系统] 存档读取成功！已恢复至第 {self.level} 波。")
            return True
        except Exception as e:
            print(f"\n[系统错误] 存档文件损坏或无法读取 ({e})，将开始新游戏。")
            return False

    # ==========================================

    def print_ui_header(self, enemy):
        """渲染战斗界面"""
        print("\n" + "=" * 50)
        print(
            f"  [ MediShield AI ] HP: {int(self.player.hp)}/{self.player.max_hp} | MP: {self.player.mp}/{self.player.max_mp}")
        print(f"  [ {enemy.name} ] HP: {int(enemy.hp)}/{enemy.max_hp}")

        if self.player.status_effects:
            print(f"  > AI 警告: {list(self.player.status_effects.keys())}")
        if enemy.status_effects:
            print(f"  > 敌方状态: {list(enemy.status_effects.keys())}")
        print("=" * 50)

    def player_turn(self, enemy):
        """处理玩家回合的输入与执行"""
        self.player.display_skills()
        print("\n背包道具:")
        print(f"  P. 修复补丁 (剩余: {self.player.inventory['patch']['count']})")
        print(f"  O. 超频药剂 (剩余: {self.player.inventory['overclock']['count']})")

        while True:
            action = input("\n> 请输入指令 (数字使用技能 / 字母使用道具): ").strip().lower()

            if action == 'p':
                print(f"\n> [执行] {self.player.use_item('patch')}")
                break
            elif action == 'o':
                print(f"\n> [执行] {self.player.use_item('overclock')}")
                break

            skill = self.player.skills.get(action)
            if skill:
                if self.player.mp < skill["mp_cost"]:
                    print("[错误] 算力不足！")
                    continue

                self.player.mp -= skill["mp_cost"]
                s_name = skill["name"]

                if s_name == "追踪查杀":
                    dmg = enemy.take_damage(self.player.attack)
                    print(f"\n> [执行] 追踪查杀！造成了 {dmg} 点破坏。")
                elif s_name == "流量过滤":
                    self.player.temp_defense += 10
                    self.player.mp = min(self.player.max_mp, self.player.mp + 10)
                    print("\n> [执行] 流量过滤！防御临时提升，恢复 10 MP。")
                elif s_name == "沙箱隔离":
                    dmg = enemy.take_damage(self.player.attack * 0.5)
                    print(f"\n> [执行] 沙箱隔离！造成了 {dmg} 点伤害。")
                    if random.random() < 0.5:
                        enemy.status_effects["stunned"] = 1
                        print("  >> 成功注入隔离代码！目标下一回合瘫痪！")
                break
            else:
                print("[错误] 无效的指令。")

    def run(self):
        self.setup_files()
        print("\n>>> MediShield Security 系统上线 <<<")

        while self.player.is_alive():
            data = random.choice(self.base_threats)
            multiplier = 1.0 + (self.level - 1) * 0.2
            enemy = Threat(
                name=f"Lv.{self.level} {data['Name']}",
                hp=int(int(data['HP']) * multiplier),
                attack=int(int(data['Attack']) * multiplier),
                defense=int(int(data['Defense']) * multiplier),
                threat_type=data['Type']
            )
            print(f"\n!!! 警报：检测到第 {self.level} 波网络攻击 !!!")

            while self.player.is_alive() and enemy.is_alive():
                for msg in self.player.apply_status_effects(): print(msg)
                for msg in enemy.apply_status_effects(): print(msg)

                if not self.player.is_alive(): break

                self.print_ui_header(enemy)
                self.player_turn(enemy)

                if enemy.is_alive():
                    enemy_msg = enemy.take_action(self.player)
                    print(f"\n> [敌方回合] {enemy_msg}")

                self.player.temp_defense = 0

            # 战斗结算与自动存档
            if self.player.is_alive():
                print(f"\n>>> 第 {self.level} 波威胁已清除！恢复少量状态。 <<<")
                self.level += 1
                self.player.hp = min(self.player.max_hp, self.player.hp + 20)

                if random.random() < 0.4:
                    self.player.inventory["patch"]["count"] += 1
                    print(">> 从恶意代码中提取到了 1 个 [修复补丁]！")

                # 【新增】每波结束自动保存进度
                self.save_game()

        print("\n>>> 致命错误：防线崩溃。数据已被窃取。 <<<")
        print(f"最终守护波数: {self.level}")
        self.write_log(f"Game Over at Wave {self.level}")

        # 玩家死亡后，删除存档文件，强制从头开始（Rogue-lite经典机制）
        if os.path.exists(self.save_file):
            os.remove(self.save_file)
            print("[系统] 核心数据已擦除，旧存档已销毁。")