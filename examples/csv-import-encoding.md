## 目標：csv-import-encoding

**狀態**：定稿
**票號**：PROJ-231

**目標**：匯入 BIG5 編碼的 CSV 時不再整欄變亂碼，且不影響現有 UTF-8 檔案。

**實作方案**：csv-import-encoding-spec.md

**驗收準則**
- [x] 匯入 BIG5 檔案後，中文欄位內容與原檔一致
- [ ] 既有 UTF-8 檔案匯入結果不變（回歸測試涵蓋）
- [ ] 編碼偵測失敗時回傳可讀的錯誤訊息，不是 UnicodeDecodeError stack trace 🔧 需補測試
- [ ] 錯誤訊息對非工程使用者看得懂 ⚠️ 需人工判定

**Non-goals**
- 不處理 UTF-16 與 Shift-JIS
- 不改匯出端編碼

**關鍵假設**
- 上傳檔案大小上限 10MB，可整份讀進記憶體做編碼偵測（已確認）

**已知限制／素材**
- 現有 reader 寫死 `encoding="utf-8"`

**決策紀錄**（append-only，記「決定了什麼＋為什麼」）
- 用 BOM ＋ 前 N 行試解的兩段偵測，不引入 `chardet`：新增第三方相依要走套件審查，成本高於收益
