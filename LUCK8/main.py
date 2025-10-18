from train import train, s_predict
from prandom import throw, xthrow
from fileInteractions import exportConfig, editConfig
from printing import color, printLogo
import os, pickle, subprocess

# --- Khởi tạo config ---
if not os.path.exists("config.pkl"):
    with open("config.pkl", "wb") as f:
        pickle.dump({"kernel": "poly", "input_length": 8, "trees_in_the_forest": 100}, f)

print(color.BOLD + "Tài Xỉu Assistant A.I (Console)" + color.END)
printLogo()
print("Gõ help để xem lệnh\n")

while True:
    cmd = input(color.CYAN + ">> @TXA: " + color.END).strip()
    if cmd in ("exit","quit"):
        print("👋 Tạm biệt!")
        break

    try:
        if cmd == "help":
            print("""
Lệnh khả dụng:
  train <file>       Huấn luyện từ dữ liệu trong thư mục assets/
  throw              Tung xúc xắc 3 viên
  xthrow <n>         Tung nhiều lần để thống kê
  manual             Nhập dãy số để dự đoán
  config             Xem cấu hình
  kernel <type>      Đổi kernel (linear|poly|rbf|sigmoid)
  tree <n>           Đặt số cây trong Random Forest
  exit               Thoát chương trình
""")

        elif cmd.startswith("train"):
            parts = cmd.split()
            file = parts[1] if len(parts) > 1 else "demo.txt"
            path = "assets/" + file
            if not os.path.exists(path):
                print(color.RED + f"❌ Không tìm thấy {path}" + color.END)
            else:
                train(path)

        elif cmd == "throw":
            throw()

        elif cmd.startswith("xthrow"):
            n = int(cmd.split()[1])
            xthrow(n)

        elif cmd == "config":
            print(exportConfig())

        elif cmd.startswith("kernel"):
            newKernel = cmd.split()[1]
            editConfig("kernel", newKernel)
            print("✅ Kernel đổi thành:", newKernel)

        elif cmd.startswith("tree"):
            n = int(cmd.split()[1])
            editConfig("trees_in_the_forest", n)
            print("✅ Số cây đổi thành:", n)

        elif cmd == "manual":
            seq = input("Nhập 8 số (phân tách bằng dấu phẩy): ").strip()
            try:
                inp = [int(x) for x in seq.split(",") if x.strip()]
                if len(inp) != 8:
                    print(color.YELLOW + "⚠️ Cần nhập đúng 8 số!" + color.END)
                    continue
                results = {}
                for model in ("svr", "rf", "nn"):
                    val = s_predict([inp], model)
                    results[model] = round(float(val[0]), 4)
                print("\n🔮 Kết quả dự đoán:")
                for m, v in results.items():
                    label = "Tài" if v > 10.5 else "Xỉu"
                    c = color.GREEN if label == "Tài" else color.RED
                    print(f"{c}{m.upper()} → {v} ({label}){color.END}")
                print()
            except Exception as e:
                print(color.RED + "❌ Lỗi dự đoán:", e, color.END)

        else:
            print(color.RED + "❌ Lệnh không hợp lệ. Gõ help để xem danh sách." + color.END)

    except Exception as e:
        print(color.RED + "⚠️ Lỗi:", e, color.END)
