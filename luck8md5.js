// ✅ LUCKYWIN.JS — Dùng thuật toán từ file THUATTOAN8.TXT
// @Vinh Máy Cày 2025

const express = require("express");
const axios = require("axios");
const fs = require("fs").promises;
const cors = require("cors");

const app = express();
app.use(cors());
app.use(express.json());

// ================= CẤU HÌNH =================
const SOURCE_API_URL = "https://lucktamhahh.onrender.com/api/taixiu/lottery";
const HISTORY_FILE = "history_full.json";
const STATS_FILE = "stats_full.json";
const PORT = process.env.PORT || 2222;
const MIN_HISTORY_FOR_PATTERN = 10; // số phiên tối thiểu để bắt đầu tìm pattern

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

// ================= HÀM DỰ ĐOÁN DỰA THEO FILE TXT =================
async function predictWithFile(patternArray) {
  // chỉ bắt đầu dự đoán khi có ít nhất MIN_HISTORY_FOR_PATTERN phiên lịch sử
  if (patternArray.length < MIN_HISTORY_FOR_PATTERN) {
    return {
      du_doan: Math.random() > 0.5 ? "Tài" : "Xỉu",
      do_tin_cay: 50,
      ly_do: `Chưa đủ dữ liệu (${patternArray.length}/${MIN_HISTORY_FOR_PATTERN} phiên) để dò pattern — dự đoán ngẫu nhiên`,
      pattern_tim_thay: null,
    };
  }

  try {
    const raw = await fs.readFile("thuattoan8.txt", "utf-8");
    const clean = raw
      .split("\n")
      .map((l) => l.trim())
      .filter((l) => l && !l.startsWith("//"));

    const map = {};
    for (const line of clean) {
      const match = line.match(/"([TX]+)"\s*:\s*"([^\"]+)"/);
      if (match) {
        map[match[1]] = match[2];
      }
    }

    const current = patternArray.slice(-8).join("");
    let du_doan = map[current] || (Math.random() > 0.5 ? "Tài" : "Xỉu");
    let do_tin_cay = map[current] ? 95 : 60;
    let ly_do;
    let pattern_tim_thay = map[current] ? current : null;

    if (map[current]) {
      ly_do = `Phát hiện pattern "${current}" trong file thuattoan8.txt → dự đoán ${du_doan}`;
    } else {
      ly_do = `Không tìm thấy pattern trong file, chọn ngẫu nhiên (${current})`;
    }

    return { du_doan, do_tin_cay, ly_do, pattern_tim_thay };
  } catch (err) {
    return {
      du_doan: "Xỉu",
      do_tin_cay: 50,
      ly_do: `Lỗi đọc file: ${err.message}`,
      pattern_tim_thay: null,
    };
  }
}

// ================= API CHÍNH =================
app.get("/api/luckwin/vinhmaycay", async (req, res) => {
  let sourceData;
  try {
    const response = await axios.get(SOURCE_API_URL, { timeout: 10000 });
    if (response.data && response.data.Phien) sourceData = response.data;
    else throw new Error("API gốc không đúng định dạng");
  } catch (err) {
    return res.status(502).json({ error: `Không thể kết nối đến API gốc: ${err.message}` });
  }

  const phien = sourceData.Phien;
  const xuc_xac = [
    sourceData.Xuc_xac1,
    sourceData.Xuc_xac2,
    sourceData.Xuc_xac3,
  ];
  const tong = sourceData["Tổng"] || xuc_xac[0] + xuc_xac[1] + xuc_xac[2];
  const ket_qua = tong >= 11 ? "Tài" : "Xỉu";

  const history = await loadData(HISTORY_FILE, []);
  const stats = await loadData(STATS_FILE, {
    so_lan_dung: 0,
    so_lan_sai: 0,
    last_prediction: null,
  });

  if (stats.last_prediction && stats.last_prediction.phien_du_doan === phien) {
    const duDoanTruoc = stats.last_prediction.du_doan;
    if (duDoanTruoc.startsWith(ket_qua)) stats.so_lan_dung++;
    else stats.so_lan_sai++;
  }

  if (!history.some((h) => h.phien === phien)) {
    history.unshift({ phien, tong, ket_qua, xuc_xac });
    if (history.length > 300) history.pop();
    await saveData(HISTORY_FILE, history);
  }

  const patternArray = history.map((h) => (h.ket_qua === "Tài" ? "T" : "X")).reverse();
  const predict = await predictWithFile(patternArray);
  const phienTiepTheo = String(parseInt(phien) + 1);

  stats.last_prediction = {
    phien_du_doan: phienTiepTheo,
    du_doan: predict.du_doan,
  };
  await saveData(STATS_FILE, stats);

  res.json({
    id: "@Vinh Máy Cày",
    phien,
    xuc_xac,
    tong,
    ket_qua,
    pattern: patternArray.join("").slice(-30),
    pattern_tim_thay: predict.pattern_tim_thay,
    du_doan: {
      phien_tiep_theo: phienTiepTheo,
      du_doan: predict.du_doan,
      xac_suat: predict.do_tin_cay + "%",
      ly_do: predict.ly_do,
    },
    thong_ke: stats,
  });
});

// ================= KHỞI ĐỘNG SERVER =================
app.listen(PORT, () => console.log(`🚀 LUCKYWIN SERVER (THUATTOAN8.TXT) chạy tại cổng ${PORT}`));
