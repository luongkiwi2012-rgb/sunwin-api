// ✅ LUCKYWIN.JS — Dùng riêng THUATTOAN.JS
// @Vinh Máy Cày 2025

const express = require("express");
const axios = require("axios");
const fs = require("fs").promises;
const cors = require("cors");
const { UltraDicePredictionSystem } = require("./thuattoan");

const app = express();
app.use(cors());
app.use(express.json());

// ================= CẤU HÌNH =================
const SOURCE_API_URL = "https://lucktamhahh.onrender.com/api/taixiu/lottery";
const HISTORY_FILE = "history_full.json";
const STATS_FILE = "stats_full.json";
const PORT = process.env.PORT || 2222;

// ================= HÀM HỖ TRỢ =================
async function loadData(filename, defaultData) {
  try {
    const data = await fs.readFile(filename, "utf-8");
    return JSON.parse(data);
  } catch {
    return defaultData;
  }
}

async function saveData(filename, data) {
  await fs.writeFile(filename, JSON.stringify(data, null, 2), "utf-8");
}

// ================= HÀM DỰ ĐOÁN =================
function predictWithThuatToan(historyArray) {
  const system = new UltraDicePredictionSystem();

  // Nạp dữ liệu lịch sử
  for (const r of historyArray) system.addResult(r);

  // Gọi model theo độ ưu tiên
  const result =
    system.model2() ||
    system.model1() ||
    system.model3() ||
    system.model4() ||
    system.model5();

  if (!result) {
    return {
      du_doan: "T",
      do_tin_cay: 60,
      ly_do: "Không phát hiện pattern mạnh",
    };
  }

  return {
    du_doan: result.prediction,
    do_tin_cay: Math.round(result.confidence * 100),
    ly_do: result.reason,
  };
}

// ================= API CHÍNH =================
app.get("/api/luckwin/vinhmaycay", async (req, res) => {
  let sourceData;
  try {
    const response = await axios.get(SOURCE_API_URL, { timeout: 10000 });
    if (response.data && response.data.Phien) sourceData = response.data;
    else throw new Error("API gốc không đúng định dạng");
  } catch (err) {
    return res
      .status(502)
      .json({ error: `Không thể kết nối đến API gốc: ${err.message}` });
  }

  const phien = sourceData.Phien;
  const xuc_xac = [
    sourceData.Xuc_xac1,
    sourceData.Xuc_xac2,
    sourceData.Xuc_xac3,
  ];
  const tong =
    sourceData["Tổng"] || xuc_xac[0] + xuc_xac[1] + xuc_xac[2];
  const ket_qua = tong >= 11 ? "Tài" : "Xỉu";

  // --- Tải thống kê ---
  const history = await loadData(HISTORY_FILE, []);
  const stats = await loadData(STATS_FILE, {
    so_lan_dung: 0,
    so_lan_sai: 0,
    last_prediction: null,
  });

  // --- Cập nhật thống kê ---
  if (
    stats.last_prediction &&
    stats.last_prediction.phien_du_doan === phien
  ) {
    const duDoanTruoc = stats.last_prediction.du_doan;
    if (duDoanTruoc.startsWith(ket_qua)) stats.so_lan_dung++;
    else stats.so_lan_sai++;
  }

  // --- Cập nhật lịch sử ---
  if (!history.some((h) => h.phien === phien)) {
    history.unshift({ phien, tong, ket_qua, xuc_xac });
    if (history.length > 300) history.pop();
    await saveData(HISTORY_FILE, history);
  }

  // --- Chuỗi pattern & dự đoán ---
  const patternArray = history
    .map((h) => (h.ket_qua === "Tài" ? "T" : "X"))
    .reverse();
  const predict = predictWithThuatToan(patternArray);
  const phienTiepTheo = String(parseInt(phien) + 1);

  stats.last_prediction = {
    phien_du_doan: phienTiepTheo,
    du_doan: predict.du_doan === "T" ? "Tài" : "Xỉu",
  };
  await saveData(STATS_FILE, stats);

  // --- Trả kết quả ---
  res.json({
    id: "@Vinh Máy Cày",
    phien,
    xuc_xac,
    tong,
    ket_qua,
    pattern: patternArray.join("").slice(-30),
    du_doan: {
      phien_tiep_theo: phienTiepTheo,
      du_doan: predict.du_doan === "T" ? "Tài" : "Xỉu",
      xac_suat: predict.do_tin_cay + "%",
      ly_do: predict.ly_do,
    },
    thong_ke: stats,
  });
});

// ================= KHỞI ĐỘNG SERVER =================
app.listen(PORT, () =>
  console.log(`🚀 LUCKYWIN SERVER (THUATTOAN.JS) chạy tại cổng ${PORT}`)
);
