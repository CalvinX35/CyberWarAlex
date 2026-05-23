from flask import Flask, render_template, request, redirect, url_for
import json
import os
import random
from entities import Player, Threat, SKILL_DB, BOSS_DB

app = Flask(__name__)

# 全局游戏状态存储字典，在内存中追踪当前回合的数据
# Global game state storage dictionary, tracking current turn data in memory
game_state = {
    "screen": "menu",
    "player": None,
    "enemy": None,
    "current_boss_id": None,
    "old_logs": [],
    "new_logs": [],
    "battle_status": "active"
}

SAVE_FILE = "cyberwar_save.json"

# 将系统日志信息写入当前状态的方法
# Method to write system log messages to the current state
def log_msg(msg, role="system"):
    game_state["new_logs"].append({"role": role, "text": msg})

# 合并旧日志并控制日志列表最大长度，防止内存溢出
# Merge old logs and control the maximum length of the log list to prevent memory overflow
def commit_logs():
    game_state["old_logs"].extend(game_state["new_logs"])
    game_state["new_logs"] = []
    if len(game_state["old_logs"]) > 40:
        game_state["old_logs"] = game_state["old_logs"][-40:]

# 初始化全新游戏
# Initialize a brand new game
def init_new_game():
    """初始化全新战局"""
    """Initialize a brand new battle"""
    # 【修复要点1】点击新游戏时立刻从物理磁盘抹除旧存档，切断数据污染
    # [Fix 1] Immediately erase old save from physical disk when clicking New Game to cut off data pollution
    if os.path.exists(SAVE_FILE):
        try:
            os.remove(SAVE_FILE)
        except Exception as e:
            print(f"Failed to clear old save: {e}")

    game_state["player"] = Player(name="Alex (MediShield AI)")
    game_state["enemy"] = None
    game_state["current_boss_id"] = None
    game_state["old_logs"] = []
    game_state["new_logs"] = []
    game_state["battle_status"] = "active"
    save_game_to_json()  # 建立全新的、干净的初始快照 / Create a brand new, clean initial snapshot

# 动态提取BOSS数据库信息，生成关卡强度的敌人实例
# Dynamically extract BOSS database info to generate enemy instance scaling with level difficulty
def start_boss_battle(boss_id):
    """【数据驱动】动态提取图鉴数据生成敌对实体"""
    """[Data Driven] Dynamically extract index data to generate hostile entities"""
    player = game_state["player"]
    game_state["current_boss_id"] = boss_id
    game_state["battle_status"] = "active"
    game_state["old_logs"] = []
    game_state["new_logs"] = []

    # 获取动态难度系数
    # Get dynamic difficulty scaling factor
    scale_factor = 1.0 + (player.level - 1) * 0.12
    boss_lv = player.level

    # 核心重构：直接从 BOSS_DB 字典读取统一数据，摒弃硬编码
    # Core refactoring: Read unified data directly from BOSS_DB dict, discarding hardcoding
    boss_data = BOSS_DB.get(boss_id)
    if not boss_data:
        # 防御性编程：以防传入无效ID引发崩溃
        # Defensive programming: Prevent crash in case of invalid ID input
        return redirect(url_for("index"))

    # 组装数据并实例化
    # Assemble data and instantiate
    full_name = f"Lv.{boss_lv} {boss_data['name_prefix']}"
    scaled_hp = int(boss_data['base_hp'] * scale_factor)
    scaled_atk = int(boss_data['base_atk'] * scale_factor)
    # 防御力一般不随等级膨胀过快
    # Defense generally does not inflate too fast with level
    base_def = boss_data['base_def']

    game_state["enemy"] = Threat(
        name=full_name,
        hp=scaled_hp,
        attack=scaled_atk,
        defense=base_def,
        threat_type=boss_id
    )

    player.reset_turn()
    log_msg(f"=== [Encounter] Security Alert! {game_state['enemy'].name} is invading MediShield Core Network at full speed! ===", "system")

# 将当前内存中的游戏状态持久化保存为 JSON 文件
# Persist current game state from memory into a JSON file
def save_game_to_json():
    if not game_state["player"]: return
    p = game_state["player"]
    save_data = {
        "level": p.level, "exp": p.exp, "hp": p.hp, "max_hp": p.max_hp,
        "mp": p.mp, "max_mp": p.max_mp, "attack": p.attack, "defense": p.defense,
        "crit_rate": p.crit_rate, "max_skill_slots": p.max_skill_slots,
        "unlocked_skills": p.unlocked_skills, "equipped_skills": p.equipped_skills,
        "inventory": p.inventory
    }
    with open(SAVE_FILE, "w", encoding="utf-8") as f:
        json.dump(save_data, f, indent=4, ensure_ascii=False)

# 读取本地 JSON 存档并将数据注入游戏对象
# Read local JSON save and inject data into game objects
def load_game_from_json():
    if not os.path.exists(SAVE_FILE): return False
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        init_new_game()
        p = game_state["player"]
        p.level = data["level"]
        p.exp = data["exp"]
        p.hp = data["hp"]
        p.max_hp = data["max_hp"]
        p.mp = data["mp"]
        p.max_mp = data["max_mp"]
        p.attack = data["attack"]
        p.defense = data["defense"]
        p.crit_rate = data["crit_rate"]
        p.max_skill_slots = data["max_skill_slots"]
        p.unlocked_skills = data["unlocked_skills"]
        p.equipped_skills = data["equipped_skills"]
        p.inventory = data["inventory"]
        return True
    except Exception as e:
        return False

# 渲染游戏主界面的核心路由处理
# Core route handler for rendering the main game interface
@app.route("/", methods=["GET"])
def index():
    old_logs_to_render = game_state["old_logs"].copy()
    new_logs_to_render = game_state["new_logs"].copy()
    commit_logs()

    mechanics = ""
    if game_state["enemy"]:
        t_type = game_state["enemy"].threat_type
        mechanics = BOSS_DB.get(t_type, {}).get("desc", "Unknown anomalous code.")

    return render_template(
        "index.html",
        state=game_state,
        old_logs=old_logs_to_render,
        latest_logs=new_logs_to_render,
        skill_db=SKILL_DB,
        boss_db=BOSS_DB,
        mechanics=mechanics,
        has_save=os.path.exists(SAVE_FILE)
    )


@app.route("/menu_action", methods=["POST"])
def menu_action():
    action = request.form.get("action")
    if action == "new_game":
        init_new_game()
        game_state["screen"] = "intro"
    elif action == "load_game":
        if load_game_from_json():
            game_state["screen"] = "hub"
    return redirect(url_for("index"))


# 【功能扩充2】新增显式退回到读档主界面的路由
# [Feature 2] Added explicit route to return to the main menu for loading saves
@app.route("/return_to_menu", methods=["POST"])
def return_to_menu():
    """强制断开当前连接，退回最初的主选择菜单"""
    """Force disconnect current connection, return to initial main selection menu"""
    game_state["screen"] = "menu"
    return redirect(url_for("index"))


@app.route("/skip_intro", methods=["POST"])
def skip_intro():
    game_state["screen"] = "hub"
    save_game_to_json()
    return redirect(url_for("index"))


@app.route("/select_target", methods=["POST"])
def select_target():
    boss_id = request.form.get("boss_id")
    if boss_id in BOSS_DB:
        start_boss_battle(boss_id)
        game_state["screen"] = "battle"
    return redirect(url_for("index"))

# 控制玩家技能装配与卸载的路由
# Route to control equip and unequip of player skills
@app.route("/equip_skill", methods=["POST"])
def equip_skill():
    player = game_state["player"]
    skill_id = request.form.get("skill_id")
    action = request.form.get("action")

    if action == "equip":
        if len(player.equipped_skills) < player.max_skill_slots:
            if skill_id in player.unlocked_skills and skill_id not in player.equipped_skills:
                player.equipped_skills.append(skill_id)
    elif action == "unequip":
        if skill_id in player.equipped_skills:
            player.equipped_skills.remove(skill_id)

    save_game_to_json()
    return redirect(url_for("index"))

# 战斗回合中处理玩家操作（技能释放/使用道具）的核心控制器
# Core controller handling player actions (skill cast / use items) during combat turns
@app.route("/battle_action", methods=["POST"])
def battle_action():
    player = game_state["player"]
    enemy = game_state["enemy"]
    action_code = request.form.get("action_code")

    if game_state["battle_status"] != "active":
        return redirect(url_for("index"))

    # 【功能扩充3】支持多项道具的扣减判定控制流
    # [Feature 3] Supports deduction judgment control flow for multiple items
    if action_code in ["patch", "overclock"]:
        if player.sanity > 0:
            msg = player.use_item(action_code)
            if "Insufficient" in msg:
                log_msg(msg, "system")
            else:
                player.sanity -= 1
                log_msg(f"> Alex dispatches hardware resources: {msg}", "player")
        else:
            log_msg("[Execution Denied] System overload! AP exhausted for this turn.", "system")
            return redirect(url_for("index"))

    else:
        skill_data = SKILL_DB.get(action_code)
        if skill_data:
            feedback = player.execute_skill(skill_data, enemy)
            if "[Denied]" in feedback:
                log_msg(feedback, "system")
                return redirect(url_for("index"))
            else:
                log_msg(feedback, "player")

    # 胜利结算逻辑，处理经验值与战利品掉落
    # Victory settlement logic, handling EXP and loot drops
    if not enemy.is_alive():
        game_state["battle_status"] = "victory"
        log_msg(f"\n★ [Threat Purged] Invading threat {enemy.name}'s core code has been completely formatted! ★", "system")

        boss_rewards = BOSS_DB[enemy.threat_type]
        exp_msgs = player.gain_exp(boss_rewards["exp"])
        for msg in exp_msgs: log_msg(msg, "system")

        # 【功能扩充4】严格的技能防重掉落逻辑控制流
        # [Feature 4] Strict anti-duplicate skill drop logic control flow
        for drop in boss_rewards["drops"]:
            if drop["id"] not in player.unlocked_skills:  # 去重断言：未拥有才执行roll点 / Deduplication assert: roll only if unowned
                if random.random() < drop["rate"]:
                    player.unlocked_skills.append(drop["id"])
                    new_skill_name = SKILL_DB[drop["id"]]["name"]
                    log_msg(f"✦ [Data Extraction] Reverse-compiled a new protocol: [{new_skill_name}]! Added to core library.", "system")
                    break  # 限制单次最多产出一个新技能 / Limit to max one new skill drop per encounter

        # 【功能扩充3】Boss 携带道具概率掉落运算
        # [Feature 3] Boss carried item probability drop calculation
        if "item_drops" in boss_rewards:
            for item_drop in boss_rewards["item_drops"]:
                if random.random() < item_drop["rate"]:
                    i_id = item_drop["id"]
                    if i_id in player.inventory:
                        player.inventory[i_id]["count"] += 1
                        log_msg(f"✦ [Loot Recovery] Intercepted enemy residual component: [{player.inventory[i_id]['name']}] * 1!", "system")

        save_game_to_json()
        return redirect(url_for("index"))

    return redirect(url_for("index"))

# 结束当前回合操作，触发敌方反击与结算
# End current turn operation, trigger enemy counterattack and settlement
@app.route("/end_turn", methods=["POST"])
def end_turn():
    player = game_state["player"]
    enemy = game_state["enemy"]
    if game_state["battle_status"] != "active": return redirect(url_for("index"))

    log_msg("\n--- [Network Sync] Alex's operation cycle ended, firewall awaiting enemy data packet ---", "system")
    for msg in player.apply_status_effects(): log_msg(msg, "enemy")
    for msg in enemy.apply_status_effects(): log_msg(msg, "player")

    if not player.is_alive():
        game_state["battle_status"] = "defeat"
        log_msg("\n☠ FATAL SYSTEM ERROR: Alex core heavily compromised. ☠", "enemy")
        if os.path.exists(SAVE_FILE): os.remove(SAVE_FILE)
        return redirect(url_for("index"))

    if enemy.is_alive():
        enemy_msg = enemy.take_action(player)
        log_msg(f"[Enemy Counter] {enemy_msg}", "enemy")

    player.reset_turn()
    # 【新增提示】在日志中明确告诉玩家自然恢复了MP
    # [New Prompt] Clearly notify player in logs of natural MP restoration
    log_msg(">>> [System Runtime] New operation cycle begins, automatically restored 10 Computing Power (MP).", "system")
    save_game_to_json()

    if not player.is_alive():
        game_state["battle_status"] = "defeat"
        log_msg("\n☠ FATAL SYSTEM ERROR: Alex core matrix destroyed. MediShield has fallen. ☠", "enemy")
        if os.path.exists(SAVE_FILE): os.remove(SAVE_FILE)

    return redirect(url_for("index"))


@app.route("/return_to_hub", methods=["POST"])
def return_to_hub():
    game_state["screen"] = "hub"
    game_state["enemy"] = None
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)