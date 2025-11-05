# -*- coding: utf-8 -*-
import requests, os, json, time

# === API dữ liệu Sunwin mới ===
API_URL = "https://sunwinsaygex-ew87.onrender.com/api/taixiu/sunwin"

# === Cấu hình ===
HISTORY_FILE = "history3.txt"      # Lưu lịch sử kết quả
PATTERN_FILE = "CONGTHUC3.txt"     # File công thức sinh ra
MAX_HISTORY = 20
INTERVAL = 5  # giây mỗi lần quét
MIN_HISTORY_TO_SAVE = 11  # đủ 11 phiên mới ghi công thức

# === Lưu và đọc lịch sử ===
def load_history():
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def save_history(history):
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history[-MAX_HISTORY:], f, ensure_ascii=False)
    except Exception as e:
        print("⚠️ Lỗi lưu lịch sử:", e)

# === Hàm tạo công thức tự động ===
def auto_save_pattern(history):
    """Khi đủ 11 kết quả thì tạo dòng công thức mới"""
    if len(history) < MIN_HISTORY_TO_SAVE:
        return

    pattern = " ".join(history[-11:-1])
    result = history[-1]
    line = f"{pattern} = {result}"

    # Đảm bảo file tồn tại
    if not os.path.exists(PATTERN_FILE):
        open(PATTERN_FILE, "w", encoding="utf-8").close()

    # Kiểm tra trùng lặp
    with open(PATTERN_FILE, "r", encoding="utf-8") as f:
        lines = [x.strip().lower() for x in f.readlines()]

    if line.lower() not in lines:
        with open(PATTERN_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        print("🧩 Tạo công thức mới:", line)
    else:
        print("🔁 Trùng công thức, bỏ qua:", line)

# === MAIN ===
def main():
    last_phien = None
    history = load_history()
    print(f"📜 Đã nạp {len(history)} phiên cũ:", history)

    while True:
        try:
            r = requests.get(API_URL, timeout=10)
            data = r.json()

            phien = data.get("phien")
            ket_qua = data.get("ket_qua")

            if not phien or phien == last_phien:
                time.sleep(INTERVAL)
                continue

            # Chuyển về dạng chữ thường (tài/xỉu)
            result = "tai" if ket_qua.lower().startswith("t") else "xiu"

            # Lưu và sinh công thức
            history.append(result)
            history = history[-MAX_HISTORY:]
            save_history(history)
            auto_save_pattern(history)

            print(f"✅ Phiên {phien} | Kết quả: {result}")
            last_phien = phien
            time.sleep(INTERVAL)

        except Exception as e:
            print("⚠️ Lỗi:", e)
            time.sleep(5)

if __name__ == "__main__":
    main()
