# botsun.py
# -*- coding: utf-8 -*-
import threading
import time
import sqlite3
from datetime import datetime, timedelta, date

import requests
import telebot

# ============ CẤU HÌNH ============
BOT_TOKEN = "8154049033:AAFGB0EZFlM4ciAwIy_G6PcGE88-IakBYjI"
ADMIN_IDS = [7133191568]   # admin gốc
API_URL = "http://localhost:2222/api/luckwin/vinhmaycay"
POLL_INTERVAL = 3       # giây giữa các lần gọi API
DB_PATH = "sunbot.db"

# ============ BOT ============
bot = telebot.TeleBot(BOT_TOKEN)

# Runner state
runner_thread = None
runner_stop = threading.Event()
runner_lock = threading.Lock()
active_runners = set()

# Trạng thái phiên
last_sent_phien = None
last_eval_phien = None
prev_prediction = None

# ============ DB ============
def db_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def db_init():
    con = db_conn()
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS keys (
            key_value   TEXT PRIMARY KEY,
            expire_date TEXT,
            user_id     INTEGER,
            created_by  INTEGER,
            created_at  TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS extra_admins (
            user_id INTEGER PRIMARY KEY
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            phien      INTEGER,
            prediction TEXT,
            result     TEXT,
            is_win     INTEGER,
            created_at TEXT
        )
    """)
    con.commit()
    con.close()

def is_admin(uid: int) -> bool:
    con = db_conn()
    cur = con.cursor()
    cur.execute("SELECT 1 FROM extra_admins WHERE user_id=?", (uid,))
    row = cur.fetchone()
    con.close()
    return uid in ADMIN_IDS or (row is not None)

def add_admin(uid: int):
    con = db_conn()
    cur = con.cursor()
    cur.execute("INSERT OR IGNORE INTO extra_admins (user_id) VALUES (?)", (uid,))
    con.commit()
    con.close()

def add_key(key_value: str, days: int, created_by: int):
    expire_date = None
    if days and days > 0:
        expire_date = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
    con = db_conn()
    cur = con.cursor()
    cur.execute("""
        INSERT OR REPLACE INTO keys (key_value, expire_date, user_id, created_by, created_at)
        VALUES (?, ?, COALESCE((SELECT user_id FROM keys WHERE key_value=?), NULL), ?, ?)
    """, (key_value, expire_date, key_value, created_by, datetime.now().isoformat(timespec="seconds")))
    con.commit()
    con.close()

def del_key(key_value: str):
    con = db_conn()
    cur = con.cursor()
    cur.execute("DELETE FROM keys WHERE key_value=?", (key_value,))
    con.commit()
    con.close()

def get_key_info(key_value: str):
    con = db_conn()
    cur = con.cursor()
    cur.execute("SELECT key_value, expire_date, user_id FROM keys WHERE key_value=?", (key_value,))
    row = cur.fetchone()
    con.close()
    if not row:
        return None
    return {"key_value": row[0], "expire_date": row[1], "user_id": row[2]}

def bind_key_to_user(key_value: str, uid: int) -> bool:
    info = get_key_info(key_value)
    if not info:
        return False
    if info["user_id"] is None:
        con = db_conn()
        cur = con.cursor()
        cur.execute("UPDATE keys SET user_id=? WHERE key_value=?", (uid, key_value))
        con.commit()
        con.close()
        return True
    return info["user_id"] == uid

def user_has_active_key(uid: int) -> bool:
    con = db_conn()
    cur = con.cursor()
    cur.execute("SELECT expire_date FROM keys WHERE user_id=?", (uid,))
    rows = cur.fetchall()
    con.close()
    if not rows:
        return False
    today = date.today()
    for (exp,) in rows:
        if not exp:
            return True
        try:
            if datetime.strptime(exp, "%Y-%m-%d").date() >= today:
                return True
        except:
            pass
    return False

def key_is_valid_for_user(key_value: str, uid: int) -> (bool, str):
    info = get_key_info(key_value)
    if not info:
        return (False, "❌ Key không tồn tại.")
    if info["expire_date"]:
        try:
            if datetime.strptime(info["expire_date"], "%Y-%m-%d").date() < date.today():
                return (False, "❌ Key đã hết hạn.")
        except:
            return (False, "❌ Key lỗi ngày hết hạn.")
    if info["user_id"] is None:
        if not bind_key_to_user(key_value, uid):
            return (False, "❌ Không thể gán key.")
        return (True, "✅ Key hợp lệ, đã gán vào tài khoản của bạn.")
    elif info["user_id"] != uid:
        return (False, "❌ Key đã được kích hoạt bởi tài khoản khác.")
    else:
        return (True, "✅ Key hợp lệ.")

def list_all_keys():
    con = db_conn()
    cur = con.cursor()
    cur.execute("SELECT key_value, expire_date, user_id, created_by, created_at FROM keys ORDER BY created_at DESC")
    rows = cur.fetchall()
    con.close()
    return rows

def add_history(phien: int, prediction: str, result: str, is_win: bool):
    con = db_conn()
    cur = con.cursor()
    cur.execute("""
        INSERT INTO history (phien, prediction, result, is_win, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (phien, prediction, result, 1 if is_win else 0, datetime.now().isoformat(timespec="seconds")))
    con.commit()
    con.close()

def get_history(limit=20):
    con = db_conn()
    cur = con.cursor()
    cur.execute("""
        SELECT phien, prediction, result, is_win, created_at
        FROM history ORDER BY id DESC LIMIT ?
    """, (limit,))
    rows = cur.fetchall()
    con.close()
    return rows

def get_active_users():
    uids = set(ADMIN_IDS)
    con = db_conn()
    cur = con.cursor()
    cur.execute("SELECT user_id, expire_date FROM keys WHERE user_id IS NOT NULL")
    rows = cur.fetchall()
    con.close()
    today = date.today()
    for uid, exp in rows:
        if not uid:
            continue
        if not exp:
            uids.add(uid)
        else:
            try:
                if datetime.strptime(exp, "%Y-%m-%d").date() >= today:
                    uids.add(uid)
            except:
                pass
    return list(uids)

# ============ HỖ TRỢ ============
import re

def escape_markdown_v2(text: str) -> str:
    escape_chars = r'_*[]()~`>#+-=|{}.!'
    return re.sub(f'([{re.escape(escape_chars)}])', r'\\\1', text)

def broadcast_message(text: str):
    text = f"*{escape_markdown_v2(text)}*"
    for uid in get_active_users():
        try:
            bot.send_message(uid, text, parse_mode="MarkdownV2")
        except Exception as e:
            print(f"[SEND] lỗi gửi tới {uid}: {e}")

# ============ API & FORMAT ============
def fetch_data():
    try:
        r = requests.get(API_URL, timeout=6)
        if r.status_code == 200:
            data = r.json()

            du_doan_raw = data.get("du_doan")
            if isinstance(du_doan_raw, dict):
                du_doan = du_doan_raw.get("du_doan")
                phien_tiep = du_doan_raw.get("phien_tiep_theo")
                ty_le = du_doan_raw.get("xac_suat")
                reason = "\n".join(du_doan_raw.get("reason", []))
            else:
                du_doan = du_doan_raw
                phien_tiep = data.get("phien_tiep_theo")
                ty_le = None
                reason = ""

            return {
                "Phien": data.get("phien"),
                "Xuc_xac": data.get("xuc_xac", []),
                "Tong": data.get("tong"),
                "Ket_qua": data.get("ket_qua"),
                "Pattern": data.get("pattern"),
                "Phien_tiep_theo": phien_tiep,
                "Du_doan": du_doan,
                "Ty_le": ty_le,
                "Reason": reason
            }
        else:
            print(f"[API] status={r.status_code}")
    except Exception as e:
        print(f"[API] lỗi: {e}")
    return None

def format_analysis_message(data):
    phien = data.get("Phien", "?")
    tong = data.get("Tong", "?")
    ket_qua = data.get("Ket_qua", "?")
    pattern = data.get("Pattern", "?")

    du_doan = data.get("Du_doan", "?")
    ty_le = data.get("Ty_le", "?")
    phien_tiep = data.get("Phien_tiep_theo", "?")
    reason = data.get("Reason", "")

    xuc_xac = data.get("Xuc_xac", [])
    if isinstance(xuc_xac, list):
        xuc_str = " + ".join(map(str, xuc_xac))
    else:
        xuc_str = str(xuc_xac)

    return (
        f"📌 Phiên: {phien}\n"
        f"🎲 Xúc xắc: {xuc_str} = {tong}\n"
        f"🏆 Kết quả: {ket_qua}\n"
        f"📊 Pattern: {pattern}\n\n"
        f"🤖 Dự đoán phiên {phien_tiep}: {du_doan}\n"
    )

def format_evaluation_message(phien: int, du_doan: str, tong: int) -> str:
    ket_qua = "Tài" if tong >= 11 else "Xỉu"
    status = "✅ ĐÚNG" if du_doan.lower() == ket_qua.lower() else "❌ SAI"
    return f"📌 PHIÊN {phien}: {status}"

# ============ LOGIC ============
def runner_loop():
    global last_sent_phien, last_eval_phien, prev_prediction
    print("▶️ Runner bắt đầu...")

    while True:
        if runner_stop.is_set():
            break

        with runner_lock:
            if not active_runners:
                time.sleep(1)
                continue

        data = fetch_data()
        if data:
            try:
                phien_vua_xong = int(data.get("Phien", 0))
                tong = int(data.get("Tong", 0))
                du_doan = (data.get("Du_doan") or "").title()
                phien_tiep = int(data.get("Phien_tiep_theo", 0)) if data.get("Phien_tiep_theo") else phien_vua_xong + 1
            except Exception as e:
                print(f"[ERROR] Lỗi đọc dữ liệu API: {e}")
                continue

            # 🔹 Báo kết quả và lưu lịch sử
            if prev_prediction and tong:
                if prev_prediction.get("phien") == phien_vua_xong and last_eval_phien != phien_vua_xong:
                    ket_qua = "Tài" if tong >= 11 else "Xỉu"
                    du_doan_truoc = prev_prediction.get("du_doan")
                    is_win = du_doan_truoc.lower() == ket_qua.lower()

                    msg_eval = format_evaluation_message(phien_vua_xong, du_doan_truoc, tong)
                    broadcast_message(msg_eval)
                    add_history(phien_vua_xong, du_doan_truoc, ket_qua, is_win)
                    last_eval_phien = phien_vua_xong

            # 🔹 Gửi dự đoán mới
            if phien_vua_xong != last_sent_phien:
                try:
                    broadcast_message(format_analysis_message(data))
                    prev_prediction = {
                        "phien": phien_tiep,
                        "du_doan": du_doan
                    }
                    last_sent_phien = phien_vua_xong
                except Exception as e:
                    print(f"[BOT ERROR] {e}")

        for _ in range(int(POLL_INTERVAL)):
            if runner_stop.is_set():
                break
            time.sleep(1)

    with runner_lock:
        active_runners.clear()
    print("⏹️ Runner đã dừng.")

# ============ COMMANDS ============
@bot.message_handler(commands=['start'])
def cmd_start(m):
    bot.send_message(m.chat.id, "SunWin bot. Dùng /help để xem lệnh.")

@bot.message_handler(commands=['help'])
def cmd_help(m):
    txt = (
        "📖 LỆNH HỖ TRỢ\n"
        "• /chaybot <key> — chạy bot (yêu cầu key hợp lệ)\n"
        "• /dungbot — tắt bot của bạn (người khác vẫn chạy)\n"
        "• /taokey <key> <so_ngay> — (admin) tạo key\n"
        "• /xoakey <key> — (admin) xoá key\n"
        "• /themadmin <user_id> — (admin) thêm admin phụ\n"
        "• /danhsach — (admin) liệt kê key\n"
        "• /lichsu — (admin) lịch sử dự đoán\n"
    )
    bot.send_message(m.chat.id, txt)

@bot.message_handler(commands=['chaybot'])
def cmd_chaybot(m):
    global runner_thread, runner_stop
    parts = m.text.split()
    if len(parts) != 2:
        return bot.send_message(m.chat.id, "⚠ Dùng: /chaybot <key>")
    key_value = parts[1].strip()
    ok, msg = key_is_valid_for_user(key_value, m.from_user.id)
    if not ok:
        return bot.send_message(m.chat.id, msg)

    with runner_lock:
        was_empty = len(active_runners) == 0
        active_runners.add(m.from_user.id)

    if (not runner_thread) or (not runner_thread.is_alive()):
        runner_stop.clear()
        runner_thread = threading.Thread(target=runner_loop, daemon=True)
        runner_thread.start()
        bot.send_message(m.chat.id, "🚀 ĐÃ BẬT RUNNER. " + msg)
    else:
        if was_empty:
            bot.send_message(m.chat.id, "🚀 Bạn đã bật runner. " + msg)
        else:
            bot.send_message(m.chat.id, "ℹ️ Bạn đã tham gia chạy. Runner đang hoạt động. " + msg)

@bot.message_handler(commands=['dungbot'])
def cmd_dungbot(m):
    global runner_thread, runner_stop
    uid = m.from_user.id

    if is_admin(uid):
        runner_stop.set()
        with runner_lock:
            active_runners.clear()
        return bot.send_message(m.chat.id, "⏹️ Admin đã dừng toàn bộ runner.")

    if not user_has_active_key(uid):
        return bot.send_message(m.chat.id, "❌ Bạn chưa có key còn hạn.")

    with runner_lock:
        if uid in active_runners:
            active_runners.remove(uid)
            if not active_runners:
                runner_stop.set()
                return bot.send_message(m.chat.id, "⏹ Bạn đã tắt runner — hiện không còn ai chạy.")
            else:
                return bot.send_message(m.chat.id, "✅ Bạn đã tắt runner cho chính bạn. Người khác vẫn đang chạy.")
        else:
            return bot.send_message(m.chat.id, "ℹ️ Bạn chưa bật runner.")

@bot.message_handler(commands=['taokey'])
def cmd_taokey(m):
    if not is_admin(m.from_user.id):
        return bot.reply_to(m, "❌ Bạn không có quyền.")
    parts = m.text.split()
    if len(parts) != 3:
        return bot.reply_to(m, "⚠ Dùng: /taokey <key> <so_ngay>")
    key_value = parts[1].strip()
    try:
        days = int(parts[2])
    except:
        return bot.reply_to(m, "⚠ <so_ngay> phải là số nguyên.")
    add_key(key_value, days, m.from_user.id)
    if days > 0:
        exp = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
        bot.reply_to(m, f"✅ Đã tạo key `{key_value}`, hết hạn {exp}", parse_mode="Markdown")
    else:
        bot.reply_to(m, f"✅ Đã tạo key `{key_value}`, KHÔNG HẾT HẠN", parse_mode="Markdown")

@bot.message_handler(commands=['xoakey'])
def cmd_xoakey(m):
    if not is_admin(m.from_user.id):
        return bot.reply_to(m, "❌ Bạn không có quyền.")
    parts = m.text.split(maxsplit=1)
    if len(parts) != 2:
        return bot.reply_to(m, "⚠ Dùng: /xoakey <key>")
    del_key(parts[1].strip())
    bot.reply_to(m, "🗑 Đã xoá key.")

@bot.message_handler(commands=['themadmin'])
def cmd_themadmin(m):
    if not is_admin(m.from_user.id):
        return bot.reply_to(m, "❌ Bạn không có quyền.")
    parts = m.text.split(maxsplit=1)
    if len(parts) != 2:
        return bot.reply_to(m, "⚠ Dùng: /themadmin <user_id>")
    try:
        uid = int(parts[1])
    except:
        return bot.reply_to(m, "⚠ user_id phải là số.")
    add_admin(uid)
    bot.reply_to(m, f"✅ Đã thêm admin {uid}")

@bot.message_handler(commands=['danhsach'])
def cmd_danhsach(m):
    if not is_admin(m.from_user.id):
        return bot.reply_to(m, "❌ Bạn không có quyền.")
    rows = list_all_keys()
    if not rows:
        return bot.reply_to(m, "📋 Chưa có key nào.")
    lines = ["📋 DANH SÁCH KEY:"]
    for key_value, expire_date, user_id, created_by, created_at in rows:
        exp = expire_date if expire_date else "Không hết hạn"
        owner = user_id if user_id is not None else "Chưa kích hoạt"
        lines.append(f"- {key_value} | HSD: {exp} | Owner: {owner} | Tạo bởi: {created_by}")
    bot.reply_to(m, "\n".join(lines))

@bot.message_handler(commands=['lichsu'])
def cmd_lichsu(m):
    if not is_admin(m.from_user.id):
        return bot.reply_to(m, "❌ Bạn không có quyền.")
    rows = get_history(limit=20)
    if not rows:
        return bot.reply_to(m, "📂 Chưa có lịch sử.")
    msg = ["📂 LỊCH SỬ 20 PHIÊN:"]
    for phien, prediction, result, is_win, created_at in rows:
        status = "✅" if is_win == 1 else "❌"
        msg.append(f"- {created_at} | Phiên {phien}: dự đoán {prediction} {status} kết quả {result}")
    text = "\n".join(msg)
    bot.reply_to(m, text[:3900])

# ============ MAIN ============
if __name__ == "__main__":
    db_init()
    print("Khởi động bot SunWin...")
    bot.infinity_polling()