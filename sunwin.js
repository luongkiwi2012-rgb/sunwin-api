// ✅ LUCKYWIN.JS — pattern từ trái sang phải, chuẩn công thức

const express = require("express");
const axios = require("axios");
const fs = require("fs").promises;
const cors = require("cors");

const app = express();
app.use(cors());
app.use(express.json());

const SOURCE_API_URL = "https://sunwinsaygex.onrender.com/api/taixiu/sunwin";
const HISTORY_FILE = "history_full.json";
const PORT = process.env.PORT || 2222;
const AUTO_FETCH_INTERVAL = 5000;

// ================= HÀM LƯU/ĐỌC =================
async function saveData(path, data) {
  await fs.writeFile(path, JSON.stringify(data, null, 2));
}
async function loadData(path, defaultValue) {
  try {
    const data = await fs.readFile(path, "utf8");
    return JSON.parse(data);
  } catch {
    return defaultValue;
  }
}

// ================= THUẬT TOÁN =================
function predict(historyArray) {
  if (historyArray.length < 2) return "Chưa đủ 2 phiên";

  const last = historyArray[0];
  const prev = historyArray[1];

  // ✅ Xác định loại cầu (thuận / nghịch)
  const laCauThuan = last.ket_qua === prev.ket_qua;
  const loaiCau = laCauThuan ? "thuận" : "nghịch";

  // ✅ Công thức: xúc_xắc thứ 2 + số cuối mã phiên
  const soCuoiPhien = parseInt(String(last.phien).slice(-1));
  const xucxac2 = last.xuc_xac[1];
  const tong = xucxac2 + soCuoiPhien;
  const laChan = tong % 2 === 0;

  // ✅ Nếu tổng là chẵn → Cầu nghịch: Xỉu, Cầu thuận: Tài
  // ✅ Nếu tổng là lẻ   → Cầu nghịch: Tài, Cầu thuận: Xỉu
  const cauNghich = laChan ? "Xỉu" : "Tài";
  const cauThuan = laChan ? "Tài" : "Xỉu";

  // ✅ Tự chọn theo loại cầu hiện tại
  const duDoan = loaiCau === "thuận" ? cauThuan : cauNghich;

  return duDoan;
}

// ================= TẠO PATTERN (từ trái sang phải) =================
function getPattern(history, limit = 10) {
  // Lấy 10 phiên gần nhất nhưng đảo thứ tự: cũ -> mới
  return history
    .slice(0, limit)
    .reverse()
    .map(item => (item.ket_qua === "Tài" ? "T" : "X"))
    .join("");
}

// ================= API CHÍNH =================
app.get("/api/luckwin/vinhmaycay", async (req, res) => {
  const history = await loadData(HISTORY_FILE, []);

  if (!history.length)
    return res.json({ message: "Chưa có dữ liệu nào được tải tự động" });

  const phien = history[0].phien;
  const phien_tiep_theo = String(parseInt(phien) + 1);
  const pattern = getPattern(history);
  const du_doan = predict(history);

  res.json({
    id: "@Vinh Máy Cày",
    phien,
    xuc_xac: history[0].xuc_xac,
    tong: history[0].tong,
    ket_qua: history[0].ket_qua,
    pattern,
    phien_tiep_theo,
    du_doan
  });
});

// ================= TỰ ĐỘNG LẤY DỮ LIỆU =================
async function autoFetchData() {
  try {
    const res = await axios.get(SOURCE_API_URL, { timeout: 10000 });
    const data = res.data;
    if (!data?.phien) return;

    const history = await loadData(HISTORY_FILE, []);
    if (!history.some(h => h.phien === data.phien)) {
      history.unshift({
        phien: data.phien,
        xuc_xac: [data.xuc_xac_1, data.xuc_xac_2, data.xuc_xac_3],
        tong: data.tong,
        ket_qua: data.ket_qua,
      });
      if (history.length > 300) history.pop();
      await saveData(HISTORY_FILE, history);
      console.log(`✅ Cập nhật phiên ${data.phien}: ${data.ket_qua}`);
    }
  } catch (err) {
    console.log("⚠️ Lỗi lấy dữ liệu:", err.message);
  }
}
setInterval(autoFetchData, AUTO_FETCH_INTERVAL);

// ================= XÓA FILE KHI TẮT =================
process.on("SIGINT", async () => {
  console.log("\n🧹 Đang xóa dữ liệu cũ...");
  try {
    await fs.unlink(HISTORY_FILE).catch(() => {});
    console.log("🗑️ Đã xóa file history_full.json");
  } catch (e) {
    console.log("⚠️ Không thể xóa file:", e.message);
  }
  process.exit();
});

// ================= KHỞI ĐỘNG SERVER =================
app.listen(PORT, () => {
  console.log(`🚀 LUCKYWIN SERVER chạy tại http://localhost:${PORT}`);
  console.log("🔁 Tự động lấy dữ liệu mỗi 5 giây...");
});
