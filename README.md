# agent-goal-skills

> 兩支同時支援 [Claude Code](https://claude.com/claude-code) 與 [Codex](https://openai.com/codex/) 的 skill：動手前把長任務的**目標**問清楚，再把目標**對打**成執行 agent 照做就能收工的 spec。附一支零相依的 md → HTML 再生器。
>
> Two skills for Claude Code and Codex that interrogate a long task into a falsifiable goal, then adversarially harden it into an executable spec. Traditional-Chinese content.

長任務最貴的不是實作，是**做完才發現當初想的不是這件事**。這兩支 skill 就是把那筆成本前置：

```
define-goal   ──▶  <slug>.md        目標、驗收準則、Non-goals、關鍵假設
                        │            （每條準則都要講得出「怎樣算沒做到」）
                        ▼
goal-to-spec  ──▶  <slug>-spec.md   實作方案、已排除的做法、人工驗收清單、交棒指令
                                     （草稿先被唯讀反方 agent 打過 1–3 輪）
```

兩種平台都設為 **explicit-only**——Claude Code 用 `disable-model-invocation: true`，Codex 用 `agents/openai.yaml` 的 `allow_implicit_invocation: false`。只有你叫它才會跑；這種儀式值不值得付出成本，只有你判斷得了。

## 安裝

### Claude Code

```sh
git clone https://github.com/AngusLu0731/agent-goal-skills.git
cd agent-goal-skills
cp -r define-goal goal-to-spec ~/.claude/skills/
cp -r goal-render ~/.claude/goal-render      # HTML 再生器（選配，但兩支 skill 都會找它）
```

### Codex

```sh
git clone https://github.com/AngusLu0731/agent-goal-skills.git
cd agent-goal-skills
mkdir -p ~/.codex/skills
cp -r codex/define-goal codex/goal-to-spec ~/.codex/skills/
```

Codex 版的每支 skill 都自帶 renderer 與 template，不需要另外安裝 `goal-render`；安裝後從下一個 turn 起可用。

只用 Python 標準庫，沒有 `pip install`。

## 用法

```text
Claude Code: /define-goal      /goal-to-spec
Codex:       $define-goal      $goal-to-spec
```

`define-goal` 會訪談並產出目標檔（+ HTML）；`goal-to-spec` 會讀目標檔、對打、產出 spec（+ HTML），最後印交棒指令。

`examples/` 有一組完整的產出可以先看：[目標檔](examples/csv-import-encoding.md)、[spec](examples/csv-import-encoding-spec.md)，以及對應的 HTML。

## HTML 再生

md 是唯一真相來源，HTML 是單向產物——**不要手改產出的 `.html`，下次 render 會整份覆蓋**。

```sh
# Claude Code
python3 ~/.claude/goal-render/render_goal_html.py <md 路徑> [-o 輸出路徑] [--mode goal|spec]

# Codex（兩支 skill 內附的 renderer 功能相同）
python3 ~/.codex/skills/define-goal/scripts/render_goal_html.py <md 路徑> [-o 輸出路徑] [--mode goal|spec]
```

模式由檔名判定（`*-spec.md` → spec），兩種模式都直接吃上面那兩支 skill 的既有骨架，不需要為了出 HTML 改寫 md：

| | goal 模式 | spec 模式 |
|---|---|---|
| 頁首 | 狀態 pill、票號、驗收準則進度、🔧/⚠️ 計數 | 同左，多一個 `spec` 標記 |
| 閘門 | — | 〈未決爭點〉非「無」時整條翻紅：**不得產出交棒指令** |
| 版面 | 欄位表 ＋ 各區塊卡片 | 〈給執行 agent 的指示〉藍底、〈人工驗收清單〉橘底 |
| 互動 | — | 〈交棒指令〉虛線框 ＋ 一鍵複製 |

支援的 md 是刻意收斂的子集（h2–h6、有序／無序清單、checkbox、表格、fenced code、blockquote、段落）。這兩支 skill 產出的結構固定且已知，通用 parser 只會帶來難查的錯。要改排版就改 `goal-render/assets/goal-template.html`，改一次兩支 skill 一起生效。

## 幾條刻意的設計

**repo 沒有任何設定檔也要跑得完。** skill 需要知道的東西（硬規則入口、測試指令、worktree 慣例、分支慣例、spec 落點）走三段式降級：`PROJECT.md` 快取 → 從 repo 現有證據推論 → 預設值。**永遠不在你的 repo 裡建設定檔**——那是團隊共用、會進 commit 的東西，不該由個人 skill 生出來。

**推論結果一定要標來源。** 真正的失敗模式不是「探測不到」（那會直接報錯），是帶著一個看起來有根據的錯誤假設安靜跑完——文件裡寫的測試指令可能早就被廢掉了。所以解析完會印一張帶來源欄的表停一次，讓你一眼否決。

**反方要用沒有寫入工具的 agent 型別。** 文字禁令只是第二道保險。而且 main agent **不得自己代寫攻擊**充數——那等於拿自己的草稿打自己。

**未決爭點沒清完就不產交棒指令。** 交棒指令會明言要 agent 不要停下來問人，留著爭點它只會自己猜。

**證據句要能被只讀逐字稿的評審核對。** 差：「設定檔已還原」。好：「已執行 `cat <路徑>` 並貼出輸出，內容與開工前記錄的原文相同」。而且挑證據句要先問「這條不成立，是不是就代表任務本體沒做出來」——照「哪些現成可見」挑會撈到 lint 過關這類雜項，agent 把雜項做完就能收工。

## 目錄

```
define-goal/SKILL.md              訪談 → 目標檔
goal-to-spec/SKILL.md             目標檔 → 對打 → spec → 交棒指令
goal-render/
  render_goal_html.py             md → HTML 單向再生（標準庫，無相依）
  assets/goal-template.html       版面與色票，改這裡就好
codex/
  define-goal/                    Codex skill（含 agents/openai.yaml、renderer、template）
  goal-to-spec/                   Codex skill（含 agents/openai.yaml、renderer、template）
examples/                         一組完整產出（md + 生成的 html）
```

## 授權

MIT
