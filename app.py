from flask import Flask, render_template, request, redirect, url_for
import json
import os
import random
# 导入我们设计好的底层数据与类
from entities import Player, Threat, SKILL_DB, BOSS_DB

app = Flask(__name__)

# ==========================================
# 全局游戏状态机 (核心数据驱动)
# ==========================================
game_state = {
    "screen": "menu",  # 状态流：'menu', 'intro', 'hub', 'battle'
    "player": None,
    "enemy": None,
    "current_boss_id": None,  # 当前正在挑战的 Boss 类型
    "old_logs": [],  # 历史行动日志
    "new_logs": [],  # 本轮待渲染的最新行动日志
    "battle_status": "active"  # 'active' (交战中), 'victory' (胜利结算), 'defeat' (失败)
}

SAVE_FILE = "cyberwar_save.json"


# ==========================================
# 辅助核心业务逻辑函数
# ==========================================
def log_msg(msg, role="system"):
    """多角色日志记录中心"""
    game_state["new_logs"].append({"role": role, "text": msg})


def commit_logs():
    """清理并归档日志"""
    game_state["old_logs"].extend(game_state["new_logs"])
    game_state["new_logs"] = []
    if len(game_state["old_logs"]) > 40:
        game_state["old_logs"] = game_state["old_logs"][-40:]


def init_new_game():
    """初始化全新战局"""
    game_state["player"] = Player(name="Alex (MediShield AI)")
    game_state["enemy"] = None
    game_state["current_boss_id"] = None
    game_state["old_logs"] = []
    game_state["new_logs"] = []
    game_state["battle_status"] = "active"


def start_boss_battle(boss_id):
    """【非线性关卡逻辑】动态生成选定的 Boss 实例"""
    player = game_state["player"]
    game_state["current_boss_id"] = boss_id
    game_state["battle_status"] = "active"
    game_state["old_logs"] = []
    game_state["new_logs"] = []

    # 动态数值动态平衡：根据玩家当前的等级，Boss 也会按比例增强
    scale_factor = 1.0 + (player.level - 1) * 0.12

    if boss_id == "Ransomware":
        game_state["enemy"] = Threat("Ransomware.Crypto", int(70 * scale_factor), int(16 * scale_factor), 6,
                                     "Ransomware")
    elif boss_id == "DDoS":
        game_state["enemy"] = Threat("DDoS_Botnet.Master", int(110 * scale_factor), int(10 * scale_factor), 12, "DDoS")
    elif boss_id == "Trojan":
        game_state["enemy"] = Threat("Trojan.Stealth_Agent", int(55 * scale_factor), int(14 * scale_factor), 4,
                                     "Trojan")

    player.reset_turn()  # 玩家理智归满
    log_msg(f"=== [防线遭遇战] 安全警报！{game_state['enemy'].name} 正在全速入侵 MediShield 核心网络！ ===", "system")


# ==========================================
# 【File I/O 要求】高级 JSON 存档序列化引擎
# ==========================================
def save_game_to_json():
    """将复杂的 OOP 对象状态导出为结构化 JSON"""
    if not game_state["player"]: return
    p = game_state["player"]

    save_data = {
        "level": p.level,
        "exp": p.exp,
        "hp": p.hp,
        "max_hp": p.max_hp,
        "mp": p.mp,
        "max_mp": p.max_mp,
        "attack": p.attack,
        "defense": p.defense,
        "crit_rate": p.crit_rate,
        "max_skill_slots": p.max_skill_slots,
        "unlocked_skills": p.unlocked_skills,
        "equipped_skills": p.equipped_skills,
        "inventory": p.inventory
    }
    with open(SAVE_FILE, "w", encoding="utf-8") as f:
        json.dump(save_data, f, indent=4, ensure_ascii=False)


def load_game_from_json():
    """从 JSON 文件恢复对象的全量属性状态"""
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
        print(f"读取异常: {e}")
        return False


# ==========================================
# Flask Web 路由控制中心 (Flow Control)
# ==========================================
@app.route("/", methods=["GET"])
def index():
    """视图总控，分配上下文数据"""
    # 【核心修复】在合并前，先将旧日志和新日志的当前状态“拍个快照”（拷贝）
    old_logs_to_render = game_state["old_logs"].copy()
    new_logs_to_render = game_state["new_logs"].copy()

    # 提取完毕后，再执行合并清理操作
    commit_logs()

    # 动态组装当前战局的图鉴介绍
    mechanics = ""
    if game_state["enemy"]:
        t_type = game_state["enemy"].threat_type
        mechanics = BOSS_DB.get(t_type, {}).get("desc", "未知异常代码。")

    return render_template(
        "index.html",
        state=game_state,
        old_logs=old_logs_to_render,  # 【核心修复】传入刚才拍快照的旧日志，而不是已经被污染的全局列表
        latest_logs=new_logs_to_render,
        skill_db=SKILL_DB,
        boss_db=BOSS_DB,
        mechanics=mechanics,
        has_save=os.path.exists(SAVE_FILE)
    )


@app.route("/menu_action", methods=["POST"])
def menu_action():
    """处理主菜单交互"""
    action = request.form.get("action")
    if action == "new_game":
        init_new_game()
        game_state["screen"] = "intro"
    elif action == "load_game":
        if load_game_from_json():
            game_state["screen"] = "hub"
    return redirect(url_for("index"))


@app.route("/skip_intro", methods=["POST"])
def skip_intro():
    """剧情播放完毕，导向主基地"""
    game_state["screen"] = "hub"
    save_game_to_json()
    return redirect(url_for("index"))


@app.route("/select_target", methods=["POST"])
def select_target():
    """基地选择 Boss 关卡"""
    boss_id = request.form.get("boss_id")
    if boss_id in BOSS_DB:
        start_boss_battle(boss_id)
        game_state["screen"] = "battle"
    return redirect(url_for("index"))


@app.route("/equip_skill", methods=["POST"])
def equip_skill():
    """【技能配置逻辑】装配/卸载技能"""
    player = game_state["player"]
    skill_id = request.form.get("skill_id")
    action = request.form.get("action")  # 'equip' or 'unequip'

    if action == "equip":
        if len(player.equipped_skills) < player.max_skill_slots:
            if skill_id in player.unlocked_skills and skill_id not in player.equipped_skills:
                player.equipped_skills.append(skill_id)
    elif action == "unequip":
        if skill_id in player.equipped_skills:
            player.equipped_skills.remove(skill_id)

    save_game_to_json()  # 基地操作自动持久化
    return redirect(url_for("index"))


@app.route("/battle_action", methods=["POST"])
def battle_action():
    """【理智/指令双层扣减循环】"""
    player = game_state["player"]
    enemy = game_state["enemy"]
    action_code = request.form.get("action_code")

    if game_state["battle_status"] != "active":
        return redirect(url_for("index"))

    # 1. 道具处理逻辑
    if action_code == "patch":
        if player.sanity > 0:
            msg = player.use_item("patch")
            player.sanity -= 1
            log_msg(f"> Alex 调度硬件资源：{msg}", "player")
        else:
            log_msg("[拒绝执行] 系统过载！当前回合理智点(AP)已耗尽。", "system")
            return redirect(url_for("index"))

    # 2. 技能执行逻辑
    else:
        skill_data = SKILL_DB.get(action_code)
        if skill_data:
            feedback = player.execute_skill(skill_data, enemy)
            if "[拒绝]" in feedback:
                log_msg(feedback, "system")
                return redirect(url_for("index"))
            else:
                log_msg(feedback, "player")

    # 3. 检查敌人(Boss)是否被击杀
    if not enemy.is_alive():
        game_state["battle_status"] = "victory"
        log_msg(f"\n★ [清除成功] 入侵威胁 {enemy.name} 的核心代码已被完全格式化！ ★", "system")

        # 经验结算
        boss_rewards = BOSS_DB[enemy.threat_type]
        exp_msgs = player.gain_exp(boss_rewards["exp"])
        for msg in exp_msgs: log_msg(msg, "system")

        # 掉落结算算法：遍历该 Boss 的专属掉落池
        for drop in boss_rewards["drops"]:
            if drop["id"] not in player.unlocked_skills:
                if random.random() < drop["rate"]:
                    player.unlocked_skills.append(drop["id"])
                    new_skill_name = SKILL_DB[drop["id"]]["name"]
                    log_msg(f"✦ [数据提取成功] 从敌方残骸中逆向工程出全新协议：【{new_skill_name}】！已加入图鉴。", "system")

        save_game_to_json()
        return redirect(url_for("index"))

    return redirect(url_for("index"))


@app.route("/end_turn", methods=["POST"])
def end_turn():
    """【回合流转逻辑】玩家主动/被迫结束回合，触发敌方 AI 行动"""
    player = game_state["player"]
    enemy = game_state["enemy"]

    if game_state["battle_status"] != "active":
        return redirect(url_for("index"))

    log_msg("\n--- [网络同步] Alex 操作周期结束，防火墙等待敌方数据包回应 ---", "system")

    # 触发敌方 AI 反应
    enemy_msg = enemy.take_action(player)
    log_msg(f"[敌方反击] {enemy_msg}", "enemy")

    # 重置玩家状态进入新回合
    player.reset_turn()

    # 检查玩家是否崩溃
    if not player.is_alive():
        game_state["battle_status"] = "defeat"
        log_msg("\n☠ 致命系统错误：Alex 核心矩阵遭到毁灭性破坏。MediShield 宣告失守。 ☠", "enemy")
        if os.path.exists(SAVE_FILE): os.remove(SAVE_FILE)  # 战败删档

    return redirect(url_for("index"))


@app.route("/return_to_hub", methods=["POST"])
def return_to_hub():
    """战斗结算完毕，拔出设备返回基地"""
    game_state["screen"] = "hub"
    game_state["enemy"] = None
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)