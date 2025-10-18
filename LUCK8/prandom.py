from random import randint

def throw():
    dices = [randint(1,6) for _ in range(3)]
    total = sum(dices)
    print(f"🎲 Kết quả tung xúc xắc: {dices} (Tổng: {total}) -> {'Tài' if total > 10 else 'Xỉu'}")

def xthrow(loop):
    from collections import Counter
    results = []
    for _ in range(loop):
        total = sum(randint(1,6) for _ in range(3))
        results.append(total)
    counter = Counter(results)
    print("📊 Thống kê:")
    for k,v in sorted(counter.items()):
        print(f"{k} điểm: {v} lần")
