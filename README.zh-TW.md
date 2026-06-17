<div align="center">
  <img width="280" height="280" alt="FableAGY" src="assets/logo.jpg" />

  <h1>FableAGY</h1>

  <p>
    <strong>給 Antigravity 使用的證據導向工作流程關卡。</strong>
  </p>

  <p>
    <img alt="Antigravity Skill" src="https://img.shields.io/badge/Antigravity-Skill-black?style=for-the-badge" />
    <img alt="Claude Style" src="https://img.shields.io/badge/Claude--style-Guidance-D97745?style=for-the-badge" />
    <img alt="License AGPL-3.0-or-later" src="https://img.shields.io/badge/License-AGPL--3.0--or--later-blue?style=for-the-badge" />
    <a href="https://github.com/baskduf/FableAGY/actions/workflows/ci.yml">
      <img alt="CI" src="https://img.shields.io/github/actions/workflow/status/baskduf/FableAGY/ci.yml?branch=main&label=CI&style=for-the-badge" />
    </a>
  </p>

  <p>
    <a href="README.md">English</a> |
    <a href="README.ko.md">한국어</a> |
    <a href="README.ja.md">日本語</a> |
    <a href="README.zh-CN.md">简体中文</a> |
    繁體中文（台灣）
  </p>
</div>

---

FableAGY 是一個 Antigravity 外掛，會把 Fable 風格的工作習慣加入 Antigravity 流程：先檢查、追蹤目標、留下證據、關閉 review finding，並在宣稱完成前完成驗證。

當「漏掉一步」的代價高於「多一點流程」的代價時，它特別有用。

> FableAGY 不會複製、解鎖或取代 Fable 5 模型。
> 它不能改變模型權重、上下文長度、訓練內容或隱藏的安全系統。
> 它只提供 Antigravity-native 的工作流程指引、本地 ledger、範例、coverage accounting，以及選用的 routing 文件。

## 快速開始

安裝穩定版：

```bash
# 複製倉庫
git clone https://github.com/JazzuLu/FableAGY.git

# 透過 agy CLI 安裝插件
agy plugin install ./FableAGY
```

重新啟動 Antigravity，然後在提示詞中呼叫這個 skill：

```text
@agy-fable5 使用這個 skill 實作這個變更。
如果工作包含多個步驟，請建立 goal ledger。
最終完成前請追蹤 findings。
在說完成之前，請執行專案測試。
```

如果只想輕量檢查，可以這樣寫：

```text
使用 agy-fable5 技能快速 review 一下。
不要建立 goal ledger。只確認關鍵證據，並只回報 actionable finding。
```

## Antigravity 會有什麼不同

呼叫 `@agy-fable5` 後，Antigravity 會讀取這個 skill，並套用更嚴謹的流程：

1. 先分類任務，再開始行動。
2. 檢查 workspace、檔案、工具或被引用的來源。
3. 使用 Antigravity-native 的真實工具，而不是只依賴記憶。
4. 對較長的工作，用帶有 evidence checkpoint 的 goal 追蹤進度。
5. 對 review 敏感的工作，記錄 finding，並要求最後通過 findings gate。
6. 用測試、lint、typecheck、截圖、命令輸出、原始碼檢查或 connector readback 進行驗證。
7. 回報改了什麼、驗證了什麼，以及還剩下什麼風險。

這個 skill 強化的是流程紀律，不是模型本身的能力。

## 什麼時候適合使用

適合：

- 多步驟實作或重構。
- 根因不明顯的除錯。
- CI 失敗、發布工作、遷移或安全敏感變更。
- 未解決 finding 應該阻止最終完成的 review。
- 將 Claude/Fable 風格提示詞轉成 Antigravity-native 指引。
- 已有授權模型存取權時設定 provider bridge。

不太需要：

- 簡短回答。
- 很小的單檔修改。
- 不需要驗證的腦力激盪。
- ledger 流程比實際工作還重的任務。

## 使用者如何控制它

使用者透過提示詞控制這個 skill。最好明確寫出範圍、嚴格程度、驗證標準與停止條件。

嚴格模式：

```text
使用 agy-fable5 技能。嚴格執行。
使用 goal ledger，記錄所有 review finding，在測試和 findings gate 通過前不要說完成。
```

只分析：

```text
使用 agy-fable5 技能。只分析。
不要修改檔案。用帶有檔案和行號的 finding 回報問題。
```

有限制的實作：

```text
@agy-fable5 實作這個修正。
不要 commit、push 或刪除 branch。
執行 unit test，並回報殘餘風險。
```

除錯：

```text
@agy-fable5 除錯這個失敗。
先重現，保留多個假設，收集反證，再修正並驗證。
```

## Goal Ledger

對較長的工作，helper 會把本地狀態存到 `.agy-fable5/goals.json`。

```bash
export PATH="$PWD/bin:$PATH"

agy-fable5 goals create --brief "Migration" \
  --goal "inspect::確認目前行為和測試" \
  --goal "change::實作遷移" \
  --goal "verify::執行測試並檢查輸出"

agy-fable5 goals next
```

每個 goal 完成時都需要 evidence：

```bash
agy-fable5 goals checkpoint \
  --id G001 \
  --status complete \
  --evidence "已閱讀 importer.ts 和 import.test.ts；目前 parser 會拒絕引號內的逗號。"
```

最後一個 goal 也需要驗證證據：

```bash
agy-fable5 goals checkpoint \
  --id G003 \
  --status complete \
  --evidence "已實作帶引號的 CSV parsing，並更新測試。" \
  --verify-cmd "python3 -m unittest discover -s tests -v" \
  --verify-evidence "所有測試皆已通過。"
```

## Findings Gate

Finding 是已接受的 review 問題，在最終完成前不能被遺忘。它們會存放在 `.agy-fable5/findings.json`。

```bash
agy-fable5 findings add \
  --title "缺少最終驗證" \
  --severity high \
  --source review \
  --location "skills/agy-fable5/scripts/agy_goals.py:180" \
  --evidence "即使沒有測試執行證明，final checkpoint 也可以完成。"
```

只有在修正和驗證都完成後，才 resolve finding：

```bash
agy-fable5 findings resolve \
  --id F001 \
  --evidence "final checkpoint 現在要求提供 verification evidence。" \
  --verify-cmd "python3 -m unittest discover -s tests -v" \
  --verify-evidence "回歸測試已通過。"
```

最終完成前執行 gate：

```bash
agy-fable5 findings gate
```

只要還有 `open` 或 `blocked` finding，gate 就會失敗。最終 goal completion 在有 blocking finding 時也會失敗。

## 指令參考

| 指令 | 用途 |
| --- | --- |
| `agy-fable5 status` | 查看 findings 和 goal 進度。 |
| `agy-fable5 goals create` | 建立本地 multi-step goal ledger。 |
| `agy-fable5 goals next` | 開始或繼續下一個 goal。 |
| `agy-fable5 goals checkpoint` | 帶 evidence 將 goal 標記為 complete、failed 或 blocked。 |
| `agy-fable5 findings add` | 記錄有證據支持的 review finding。 |
| `agy-fable5 findings next` | 顯示優先權最高的 open finding。 |
| `agy-fable5 findings resolve` | 用 resolution 和 verification evidence 關閉 finding。 |
| `agy-fable5 findings gate` | 如果還有 open 或 blocked finding，則失敗。 |

如果不想修改 `PATH`，可以直接執行 checkout helper：

```bash
bin/agy-fable5 status
```

## 安裝選項

從 GitHub 安裝外掛程式：

```bash
agy plugin install https://github.com/JazzuLu/FableAGY
```

本地開發安裝：

```bash
git clone https://github.com/JazzuLu/FableAGY.git
agy plugin install ./FableAGY
```

## 本地狀態

FableAGY 會把本地任務狀態寫入 `.agy-fable5/`：

- `goals.json`：目前的 goal plan 和 evidence。
- `findings.json`：review finding 和 closeout evidence。
- `ledger.jsonl`：append-only 事件歷史。

這些檔案是本地工作狀態。除非你明確想保留任務 transcript，否則不要提交它們。

## Coverage Accounting

如果你有本地的 `CLAUDE-FABLE-5.md`，可以檢查 source-heading coverage：

```bash
python3 skills/agy-fable5/scripts/fable_coverage.py \
  --source /path/to/CLAUDE-FABLE-5.md
```

目標是 100% source-heading accounting。也就是說，每個命名的 source section 都要有 Antigravity-native 決策：implemented、adapted、unsupported 或 not applicable。這不代表模型權重等同，也不代表隱藏的 Claude/Fable runtime parity。

## 選用 Provider Bridge

模型 routing 請閱讀：

```text
skills/agy-fable5/references/provider-bridge.md
```

你需要有效的 Anthropic 存取權，以及 LiteLLM 這類 OpenAI-compatible gateway。本 repository 不提供模型存取權。

## 測試

執行 stdlib-only 測試：

```bash
python3 -m unittest discover -s tests -v
```

## 緣起與定位

FableAGY 的靈感與核心思想推導自 Claude Code 最新 **Fable 5** 模型的系統行為準則（System Guidelines）。

*   **從「聲明式提示詞」到「命令式工具鏈」**：在原始形態中，Fable 5 是作為 *聲明式的系統提示詞* 來引導 Claude 的上下文思維邏輯。FableAGY 則在 Antigravity 生態中將這些抽象的「大腦思維習慣」具象化翻譯為了**“命令式的本地執行機制”**。通過在本地工作區引入持久化的 JSON 狀態庫（`goals.json` 和 `findings.json`）及一套命令行工具，FableAGY 實現了將“自然語言下的軟性品控指令”強行落地為“由本地文件和門禁系統卡口攔截的硬性流程約束”。
*   **借鑑與適配**：本項目借鑑並適配了以下開源社區的探索與工作流思想：
    - `elder-plinius/CL4R1T4S` `ANTHROPIC/CLAUDE-FABLE-5.md` at commit `dc626fed52b06d687cdc812d51090c95ed03d575`.
    - `fivetaku/fablize` at commit `15912466994e71a234d18fe9c74b46a68fb6a07d`.
    - `itsinseong/value-for-fable` at commit `35a9bd27de961a49c343f41ac47c49114d51a328`.

## 認可

- FableAGY 已在 [sickn33/antigravity-awesome-skills#686](https://github.com/sickn33/antigravity-awesome-skills/pull/686) 中已收錄。

## 授權

AGPL-3.0-or-later。請參閱 `LICENSE`、`NOTICE` 和 `skills/agy-fable5/references/provenance.md`。
