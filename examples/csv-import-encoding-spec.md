## 給執行 agent 的指示
先讀：`importer/reader.py`、`tests/test_reader.py`、專案根的 `README.md` 與 `CLAUDE.md`。做：讓 CSV 匯入支援 BIG5。逐條滿足下方驗收準則。
完成後回填 `<goals 根>/csv-import-encoding.md`：勾選已達成的驗收準則、把〈狀態〉改成「已完成」。
push 與開 PR 不在範圍。⚠️ 標記項需人工判定，不得自行宣告達成；🔧 標記項本輪不補測試，實作照做，不要為它自行擴充測試範圍。
在 `/goal` 之下執行：不要停下來問使用者，照本檔已定的決定做完，疑問寫進最後回報。
一般執行（沒有 `/goal`）：遇到卡住停下來問使用者。

## 目標
匯入 BIG5 編碼的 CSV 時不再整欄變亂碼，且不影響現有 UTF-8 檔案。（票號：PROJ-231）

## 驗收準則
- [ ] 匯入 BIG5 檔案後中文欄位與原檔一致（逐字稿可見）
- [ ] 既有 UTF-8 檔案匯入結果不變（逐字稿可見）
- [ ] 偵測失敗時回傳可讀錯誤訊息、非 stack trace（逐字稿不可見）🔧 本輪不補測試
- [ ] 錯誤訊息對非工程使用者看得懂 ⚠️ 需人工判定

## 實作方案

改 `importer/reader.py` 的 `read_csv()`，順序如下：

1. 讀進 bytes，先看 BOM
2. 無 BOM 就依序試 `utf-8` → `big5`，第一個不拋例外的勝出
3. 兩者皆失敗時拋 `ImportEncodingError`，訊息帶檔名與下一步建議
4. 補測試：`tests/test_reader.py` 加 BIG5 與 UTF-8 回歸兩個 case

| 檔案 | 動作 |
|---|---|
| `importer/reader.py` | 新增 `_detect_encoding()`，`read_csv()` 改用它 |
| `importer/errors.py` | 新增 `ImportEncodingError` |
| `tests/test_reader.py` | BIG5 ／ UTF-8 回歸 兩個 case |

自我展示步驟（讓「UTF-8 不變」這條在逐字稿看得見）：

```sh
pytest -q tests/test_reader.py -k "encoding or utf8"
```

## 已排除的做法與理由
- 引入 `chardet` 自動偵測：新增第三方相依要走套件審查，成本高於收益；前提：若之後需要支援三種以上編碼，回來重看
- 讓使用者在上傳畫面手選編碼：把偵測成本轉嫁給使用者，而多數人不知道自己的檔案是什麼編碼；前提：若偵測誤判率實測超過 5%，回來重看

## 未決爭點
無

## Non-goals
- 不處理 UTF-16 與 Shift-JIS
- 不改匯出端編碼
- 偵測失敗的錯誤訊息本輪不補測試：該路徑只在使用者上傳壞檔時觸發，壞了下次一定會被回報，不會沒有人發現

## 人工驗收清單（⚠️ 項，Agent 做不完的最後一哩）
- [ ] 錯誤訊息可讀性：上傳一個 UTF-16 檔，看畫面跳出來的訊息，確認非工程背景的人看得懂下一步該做什麼

## 交棒指令（給使用者複製用，不是給執行 agent 的指示）
本次任務依 <spec 絕對路徑> 執行：先完整讀過該檔，照〈給執行 agent 的指示〉做，逐條滿足其中全部驗收準則。下列證據只是收工門檻，不是任務範圍。
完成前必須在對話中展示以下全部證據：
1. 已執行 `pytest -q tests/test_reader.py -k "encoding or utf8"` 並貼出輸出，BIG5 與 UTF-8 回歸兩個 case 皆 PASS
2. 已貼出 `_detect_encoding()` 的完整實作，且其中沒有引入任何第三方套件
完成後回填 <目標檔絕對路徑>：勾選已達成的驗收準則、狀態改為「已完成」。
未展示者一律視為未完成。
