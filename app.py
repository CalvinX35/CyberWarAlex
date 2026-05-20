from flask import Flask, render_template, request, redirect, url_for
import json
import os
import random
from entities import Player, Threat, SKILL_DB, BOSS_DB

app = Flask(__name__)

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


def log_msg(msg, role="system"):
    game_state["new_logs"].append({"role": role, "text": msg})


def commit_logs():
    game_state["old_logs"].extend(game_state["new_logs"])
    game_state["new_logs"] = []
    if len(game_state["old_logs"]) > 40:
        game_state["old_logs"] = game_state["old_logs"][-40:]


def init_new_game():
    """初始化全新战局"""
    # 【修复要点1】点击新游戏时立刻从物理磁盘抹除旧存档，切断数据污染
    if os.path.exists(SAVE_FILE):
        try:
            os.remove(SAVE_FILE)
        except Exception as e:
            print(f"清空旧档失败: {e}")

    game_state["player"] = Player(name="Alex (MediShield AI)")
    game_state["enemy"] = None
    game_state["current_boss_id"] = None
    game_state["old_logs"] = []
    game_state["new_logs"] = []
    game_state["battle_status"] = "active"
    save_game_to_json()  # 建立全新的、干净的初始快照


def start_boss_battle(boss_id):
    """【数据驱动】动态提取图鉴数据生成敌对实体"""
    player = game_state["player"]
    game_state["current_boss_id"] = boss_id
    game_state["battle_status"] = "active"
    game_state["old_logs"] = []
    game_state["new_logs"] = []

    # 获取动态难度系数
    scale_factor = 1.0 + (player.level - 1) * 0.12
    boss_lv = player.level

    # 核心重构：直接从 BOSS_DB 字典读取统一数据，摒弃硬编码
    boss_data = BOSS_DB.get(boss_id)
    if not boss_data:
        # 防御性编程：以防传入无效ID引发崩溃
        return redirect(url_for("index"))

    # 组装数据并实例化
    full_name = f"Lv.{boss_lv} {boss_data['name_prefix']}"
    scaled_hp = int(boss_data['base_hp'] * scale_factor)
    scaled_atk = int(boss_data['base_atk'] * scale_factor)
    # 防御力一般不随等级膨胀过快，保留基础值或轻微膨胀，此处采用基础值
    base_def = boss_data['base_def']

    game_state["enemy"] = Threat(
        name=full_name,
        hp=scaled_hp,
        attack=scaled_atk,
        defense=base_def,
        threat_type=boss_id
    )

    player.reset_turn()
    log_msg(f"=== [防线遭遇战] 安全警报！{game_state['enemy'].name} 正在全速入侵 MediShield 核心网络！ ===", "system")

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


@app.route("/", methods=["GET"])
def index():
    old_logs_to_render = game_state["old_logs"].copy()
    new_logs_to_render = game_state["new_logs"].copy()
    commit_logs()

    mechanics = ""
    if game_state["enemy"]:
        t_type = game_state["enemy"].threat_type
        mechanics = BOSS_DB.get(t_type, {}).get("desc", "未知异常代码。")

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
@app.route("/return_to_menu", methods=["POST"])
def return_to_menu():
    """强制断开当前连接，退回最初的主选择菜单"""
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


@app.route("/battle_action", methods=["POST"])
def battle_action():
    player = game_state["player"]
    enemy = game_state["enemy"]
    action_code = request.form.get("action_code")

    if game_state["battle_status"] != "active":
        return redirect(url_for("index"))

    # 【功能扩充3】支持多项道具的扣减判定控制流
    if action_code in ["patch", "overclock"]:
        if player.sanity > 0:
            msg = player.use_item(action_code)
            if "不足" in msg:
                log_msg(msg, "system")
            else:
                player.sanity -= 1
                log_msg(f"> Alex 调度硬件资源：{msg}", "player")
        else:
            log_msg("[拒绝执行] 系统过载！当前回合理智点已耗尽。", "system")
            return redirect(url_for("index"))

    else:
        skill_data = SKILL_DB.get(action_code)
        if skill_data:
            feedback = player.execute_skill(skill_data, enemy)
            if "[拒绝]" in feedback:
                log_msg(feedback, "system")
                return redirect(url_for("index"))
            else:
                log_msg(feedback, "player")

    # 胜利结算
    if not enemy.is_alive():
        game_state["battle_status"] = "victory"
        log_msg(f"\n★ [清除成功] 入侵威胁 {enemy.name} 的核心代码已被完全格式化！ ★", "system")

        boss_rewards = BOSS_DB[enemy.threat_type]
        exp_msgs = player.gain_exp(boss_rewards["exp"])
        for msg in exp_msgs: log_msg(msg, "system")

        # 【功能扩充4】严格的技能防重掉落逻辑控制流
        for drop in boss_rewards["drops"]:
            if drop["id"] not in player.unlocked_skills:  # 去重断言：未拥有才执行roll点
                if random.random() < drop["rate"]:
                    player.unlocked_skills.append(drop["id"])
                    new_skill_name = SKILL_DB[drop["id"]]["name"]
                    log_msg(f"✦ [数据提取成功] 逆向编译出全新协议：【{new_skill_name}】！已加入核心库。", "system")
                    break  # 限制单词最多产出一个新技能

        # 【功能扩充3】Boss 携带道具概率掉落运算
        if "item_drops" in boss_rewards:
            for item_drop in boss_rewards["item_drops"]:
                if random.random() < item_drop["rate"]:
                    i_id = item_drop["id"]
                    if i_id in player.inventory:
                        player.inventory[i_id]["count"] += 1
                        log_msg(f"✦ [战利品回收] 截获了敌方残存组件：【{player.inventory[i_id]['name']}】*1！", "system")

        save_game_to_json()
        return redirect(url_for("index"))

    return redirect(url_for("index"))


@app.route("/end_turn", methods=["POST"])
def end_turn():
    player = game_state["player"]
    enemy = game_state["enemy"]
    if game_state["battle_status"] != "active": return redirect(url_for("index"))

    log_msg("\n--- [网络同步] Alex 操作周期结束，防火墙等待敌方数据包回应 ---", "system")
    for msg in player.apply_status_effects(): log_msg(msg, "enemy")
    for msg in enemy.apply_status_effects(): log_msg(msg, "player")

    if not player.is_alive():
        game_state["battle_status"] = "defeat"
        log_msg("\n☠ 致命系统错误：Alex 核心遭到毁灭性破坏。 ☠", "enemy")
        if os.path.exists(SAVE_FILE): os.remove(SAVE_FILE)
        return redirect(url_for("index"))

    if enemy.is_alive():
        enemy_msg = enemy.take_action(player)
        log_msg(f"[敌方反击] {enemy_msg}", "enemy")

    player.reset_turn()
    save_game_to_json()

    if not player.is_alive():
        game_state["battle_status"] = "defeat"
        log_msg("\n☠ 致命系统错误：Alex 核心矩阵遭到毁灭性破坏。MediShield 宣告失守。 ☠", "enemy")
        if os.path.exists(SAVE_FILE): os.remove(SAVE_FILE)

    return redirect(url_for("index"))


@app.route("/return_to_hub", methods=["POST"])
def return_to_hub():
    game_state["screen"] = "hub"
    game_state["enemy"] = None
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)