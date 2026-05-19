from flask import Flask, render_template, request, redirect, url_for
from entities import Player, Threat
import json
import os

app = Flask(__name__)

# 全局游戏状态 (加入 screen 控制当前显示的界面)
game_state = {
    "screen": "menu",  # 可能的值: 'menu', 'intro', 'battle'
    "player": None,
    "enemy": None,
    "level": 1,
    "old_logs": [],  # 历史记录（直接显示）
    "new_logs": []  # 最新记录（用于打字机特效）
}

SAVE_FILE = "cyberwar_save.json"


def log_msg(msg):
    """记录最新发生的信息"""
    game_state["new_logs"].append(msg)


def commit_logs():
    """将新日志推入历史记录，并限制历史记录长度"""
    game_state["old_logs"].extend(game_state["new_logs"])
    game_state["new_logs"] = []
    if len(game_state["old_logs"]) > 30:
        game_state["old_logs"] = game_state["old_logs"][-30:]


def init_game():
    """初始化全新游戏"""
    game_state["player"] = Player(name="Alex (MediShield AI)")
    game_state["level"] = 1
    game_state["old_logs"] = []
    game_state["new_logs"] = []
    spawn_enemy()


def spawn_enemy():
    """根据当前等级生成敌人"""
    level = game_state["level"]
    hp = 50 + level * 15
    atk = 15 + level * 2
    # 简单的轮换机制生成不同类型的敌人
    if level % 3 == 0:
        game_state["enemy"] = Threat(f"Lv.{level} DDoS_Botnet", hp, atk, 5, "DDoS")
    elif level % 2 == 0:
        game_state["enemy"] = Threat(f"Lv.{level} Trojan.Stealth", hp - 20, atk - 2, 2, "Trojan")
    else:
        game_state["enemy"] = Threat(f"Lv.{level} Ransomware.Crypto", hp + 10, atk + 5, 5, "Ransomware")


def save_progress():
    """【File I/O】保存游戏进度"""
    if not game_state["player"]: return
    data = {
        "level": game_state["level"],
        "player_hp": game_state["player"].hp,
        "player_mp": game_state["player"].mp,
        "inventory": game_state["player"].inventory,
        "enemy_hp": game_state["enemy"].hp if game_state["enemy"] else 0
    }
    with open(SAVE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def load_progress():
    """【File I/O】读取游戏进度"""
    if not os.path.exists(SAVE_FILE):
        return False
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        init_game()  # 先实例化对象
        game_state["level"] = data["level"]
        game_state["player"].hp = data["player_hp"]
        game_state["player"].mp = data["player_mp"]
        game_state["player"].inventory = data["inventory"]
        spawn_enemy()
        game_state["enemy"].hp = data.get("enemy_hp", game_state["enemy"].max_hp)
        return True
    except Exception as e:
        print(f"存档读取失败: {e}")
        return False


# ================= 路由控制 =================

@app.route("/", methods=["GET"])
def index():
    # 【Bug修复】先将当前的旧日志和新日志分别提取出来，传给前端
    old_logs_to_show = game_state["old_logs"].copy()
    new_logs_to_show = game_state["new_logs"].copy()

    # 【Bug修复】提取完之后再合并，这样 state 被修改就不会影响本次前端渲染了
    commit_logs()

    # 动态获取当前敌人的机制介绍
    mechanics = ""
    if game_state["enemy"]:
        t_type = game_state["enemy"].threat_type
        if t_type == "Ransomware":
            mechanics = "残血狂暴：HP低于30%时，将发动极高伤害的终极锁定，并可能附加腐败病毒。"
        elif t_type == "DDoS":
            mechanics = "蓄力爆发：每4回合发动一次毁灭性的流量雪崩，平时会不断削减你的算力(MP)。"
        elif t_type == "Trojan":
            mechanics = "隐蔽吸血：攻击力适中，但可能会窃取你的权限。"

    return render_template(
        "index.html",
        state=game_state,
        old_logs=old_logs_to_show,  # 注意这里：新增传递干净的 old_logs
        latest_logs=new_logs_to_show,
        mechanics=mechanics,
        has_save=os.path.exists(SAVE_FILE)
    )


@app.route("/menu_action", methods=["POST"])
def menu_action():
    action = request.form.get("action")
    if action == "new_game":
        init_game()
        game_state["screen"] = "intro"
    elif action == "load_game":
        if load_progress():
            game_state["screen"] = "battle"
            log_msg(">>> 记忆核心读取成功。欢迎回来，Alex。")
    return redirect(url_for("index"))


@app.route("/start_battle", methods=["POST"])
def start_battle():
    game_state["screen"] = "battle"
    log_msg("=" * 40)
    log_msg(">>> CyberWar: Alex 战术防御面板已就绪。")
    log_msg(f">>> 警告：检测到初始入侵实体 [{game_state['enemy'].name}]！")
    log_msg("=" * 40)
    save_progress()  # 开局自动存档一次
    return redirect(url_for("index"))


@app.route("/action", methods=["POST"])
def execute_action():
    player = game_state["player"]
    enemy = game_state["enemy"]

    if not player.is_alive():
        game_state["screen"] = "menu"
        return redirect(url_for("index"))

    if not enemy.is_alive():
        game_state["level"] += 1
        player.hp = min(player.max_hp, player.hp + 20)
        spawn_enemy()
        save_progress()  # 过关自动存档
        log_msg(f"\n>>> [系统提示] 第 {game_state['level']} 波网络攻击已抵达！")
        return redirect(url_for("index"))

    action = request.form.get("action_code")
    log_msg("-" * 30)

    # 玩家行动
    if action == "patch":
        log_msg(f"> {player.use_item('patch')}")
    else:
        skill = player.skills.get(action)
        if player.mp < skill["mp_cost"]:
            log_msg("[系统错误] 算力不足！指令拒绝。")
            return redirect(url_for("index"))

        player.mp -= skill["mp_cost"]
        if skill["name"] == "追踪查杀":
            dmg = enemy.take_damage(player.attack)
            log_msg(f"> Alex 发动追踪查杀！粉碎了 {dmg} MB 的恶意代码。")
        elif skill["name"] == "流量过滤":
            player.temp_defense += 10
            player.mp = min(player.max_mp, player.mp + 10)
            log_msg("> Alex 开启流量过滤！防御临时上升，恢复 10 算力。")
        elif skill["name"] == "沙箱隔离":
            dmg = enemy.take_damage(player.attack * 0.5)
            log_msg(f"> Alex 部署沙箱隔离！造成 {dmg} 点结构破坏。")

    # 敌人死亡判定
    if not enemy.is_alive():
        log_msg(f"\n>>> 威胁 [{enemy.name}] 已被彻底根除！点击任意按钮继续。 <<<")
        return redirect(url_for("index"))

    # 敌人行动
    enemy_msg = enemy.take_action(player)
    log_msg(f"[敌方] {enemy_msg}")
    player.temp_defense = 0
    save_progress()  # 回合结束自动存档

    # 玩家死亡判定
    if not player.is_alive():
        log_msg("\n" + "=" * 30)
        log_msg(">>> 致命错误：Alex 核心防线崩溃。MediShield 数据库已泄露。 <<<")
        log_msg(">>> GAME OVER (点击继续返回主菜单) <<<")
        if os.path.exists(SAVE_FILE):
            os.remove(SAVE_FILE)  # 死亡删档 (Rogue-lite)

    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)