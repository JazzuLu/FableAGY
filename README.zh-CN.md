<div align="center">
  <img width="280" height="280" alt="FableAGY" src="assets/logo.jpg" />

  <h1>FableAGY</h1>

  <p>
    <strong>面向 Antigravity 的证据驱动工作流关卡。</strong>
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
    简体中文 |
    <a href="README.zh-TW.md">繁體中文（台灣）</a>
  </p>
</div>

---

FableAGY 是一个 Antigravity 插件，用来把 Fable 风格的工作习惯加入 Antigravity 流程：先检查，再跟踪目标，记录证据，关闭 review finding，并在声称完成前进行验证。

当“漏掉一步”的代价高于“多走一点流程”的代价时，它最有价值。

> FableAGY 不会复制、解锁或替代 Fable 5 模型。
> 它不能改变模型权重、上下文长度、训练内容或隐藏的安全系统。
> 它只提供 Antigravity-native 的工作流指导、本地 ledger、示例、coverage accounting 和可选的 routing 文档。

## 快速开始

安装稳定版：

```bash
# 克隆仓库
git clone https://github.com/JazzuLu/FableAGY.git

# 通过 agy CLI 安装插件
agy plugin install ./FableAGY
```

重启 Antigravity，然后在提示词中调用这个 skill：

```text
使用 agy-fable5 技能实现这个改动。
如果工作包含多个步骤，请创建 goal ledger。
最终完成前请跟踪 findings。
在说完成之前，请运行项目测试。
```

如果只想轻量检查，可以这样写：

```text
使用 agy-fable5 技能快速 review 一下。
不要创建 goal ledger。只检查关键证据，并只报告 actionable finding。
```

## Antigravity 会发生什么变化

调用 `agy-fable5` 技能后，Antigravity 会读取这个 skill，并采用更严格的流程：

1. 先分类任务，再开始行动。
2. 检查 workspace、文件、工具或被引用的来源。
3. 使用 Antigravity-native 的真实工具，而不是只依赖记忆。
4. 对较长任务，用带 evidence checkpoint 的 goal 跟踪进度。
5. 对 review 敏感的任务，记录 finding，并要求最终 findings gate。
6. 使用测试、lint、typecheck、截图、命令输出、源码检查或 connector readback 做验证。
7. 报告改了什么、验证了什么、还剩什么风险。

这个 skill 改进的是流程纪律，不是模型本身的能力。

## 什么时候适合使用

适合：

- 多步骤实现或重构。
- 根因不明显的调试。
- CI 失败、发布工作、迁移或安全敏感改动。
- 未解决 finding 应该阻止最终完成的 review。
- 把 Claude/Fable 风格提示词转换为 Antigravity-native 指导。
- 已有授权模型访问权限时配置 provider bridge。

不太需要：

- 简短回答。
- 很小的单文件修改。
- 不需要验证的头脑风暴。
- ledger 流程比实际工作还重的任务。

## 用户如何控制它

用户通过提示词控制这个 skill。最好明确写出范围、严格程度、验证标准和停止条件。

严格模式：

```text
使用 agy-fable5 技能。严格执行。
使用 goal ledger，记录所有 review finding，在测试和 findings gate 通过前不要说完成。
```

只分析：

```text
使用 agy-fable5 技能。只分析。
不要修改文件。用带文件和行号的 finding 报告问题。
```

带限制的实现：

```text
使用 agy-fable5 技能实现这个修复。
不要 commit、push 或删除 branch。
运行 unit test，并报告残余风险。
```

调试：

```text
使用 agy-fable5 技能调试这个失败。
先复现，保留多个假设，收集反证，再修复并验证。
```

## Goal Ledger

对于较长任务，helper 会把本地状态存到 `.agy-fable5/goals.json`。

```bash
export PATH="$PWD/bin:$PATH"

agy-fable5 goals create --brief "Migration" \
  --goal "inspect::确认当前行为和测试" \
  --goal "change::实现迁移" \
  --goal "verify::运行测试并检查输出"

agy-fable5 goals next
```

每个 goal 完成时都需要 evidence：

```bash
agy-fable5 goals checkpoint \
  --id G001 \
  --status complete \
  --evidence "已阅读 importer.ts 和 import.test.ts；当前 parser 会拒绝引号内的逗号。"
```

最后一个 goal 还需要验证证据：

```bash
agy-fable5 goals checkpoint \
  --id G003 \
  --status complete \
  --evidence "已实现带引号的 CSV parsing，并更新测试。" \
  --verify-cmd "python3 -m unittest discover -s tests -v" \
  --verify-evidence "所有测试均已通过。"
```

## Findings Gate

Finding 是已经接受的 review 问题，最终完成前不能遗忘。它们存放在 `.agy-fable5/findings.json`。

```bash
agy-fable5 findings add \
  --title "缺少最终验证" \
  --severity high \
  --source review \
  --location "skills/agy-fable5/scripts/agy_goals.py:180" \
  --evidence "即使没有测试运行证明，final checkpoint 也可以完成。"
```

只有完成修复和验证后，才 resolve finding：

```bash
agy-fable5 findings resolve \
  --id F001 \
  --evidence "final checkpoint 现在要求提供 verification evidence。" \
  --verify-cmd "python3 -m unittest discover -s tests -v" \
  --verify-evidence "回归测试已通过。"
```

最终完成前运行 gate：

```bash
agy-fable5 findings gate
```

只要还存在 `open` 或 `blocked` finding，gate 就会失败。最终 goal completion 在存在 blocking finding 时也会失败。

## 命令参考

| 命令 | 用途 |
| --- | --- |
| `agy-fable5 status` | 查看 findings 和 goal 进度。 |
| `agy-fable5 goals create` | 创建本地 multi-step goal ledger。 |
| `agy-fable5 goals next` | 开始或继续下一个 goal。 |
| `agy-fable5 goals checkpoint` | 带 evidence 将 goal 标记为 complete、failed 或 blocked。 |
| `agy-fable5 findings add` | 记录有证据支持的 review finding。 |
| `agy-fable5 findings next` | 显示优先级最高的 open finding。 |
| `agy-fable5 findings resolve` | 用 resolution 和 verification evidence 关闭 finding。 |
| `agy-fable5 findings gate` | 如果还有 open 或 blocked finding，则失败。 |

如果不想修改 `PATH`，可以直接运行 checkout helper：

```bash
bin/agy-fable5 status
```

## 安装选项

从 GitHub 安装插件：

```bash
agy plugin install https://github.com/JazzuLu/FableAGY
```

本地开发安装：

```bash
git clone https://github.com/JazzuLu/FableAGY.git
agy plugin install ./FableAGY
```

## 本地状态

FableAGY 会把本地任务状态写入 `.agy-fable5/`：

- `goals.json`：当前 goal plan 和 evidence。
- `findings.json`：review finding 和 closeout evidence。
- `ledger.jsonl`：append-only 事件历史。

这些文件是本地工作状态。除非你明确想保留任务 transcript，否则不要提交它们。

## Coverage Accounting

如果你有本地的 `CLAUDE-FABLE-5.md`，可以检查 source-heading coverage：

```bash
python3 skills/agy-fable5/scripts/fable_coverage.py \
  --source /path/to/CLAUDE-FABLE-5.md
```

目标是 100% source-heading accounting。也就是说，每个命名的 source section 都要有 Antigravity-native 决策：implemented、adapted、unsupported 或 not applicable。这不代表模型权重等同，也不代表隐藏的 Claude/Fable runtime parity。

## 可选 Provider Bridge

模型 routing 请阅读：

```text
skills/agy-fable5/references/provider-bridge.md
```

你需要有效的 Anthropic 访问权限，以及 LiteLLM 这样的 OpenAI-compatible gateway。本仓库不提供模型访问权限。

## 测试

运行 stdlib-only 测试：

```bash
python3 -m unittest discover -s tests -v
```

## 方法论对比与价值主张 (Value Proposition)

FableAGY (`agy-fable5`)、GStack 与 Superpowers Skills 在 AI 智能体软件工程生态中处于完全不同的层级：

| 维度 / 框架 | GStack (宏观团队生命周期) | Superpowers (微观编码行为约束) | FableAGY (状态账本与质量门禁) |
| --- | --- | --- | --- |
| **主要定位** | **基于角色的团队治理与阶段门禁** (Think, Plan, Build, Review, Test, Ship, Reflect) | **单兵开发行为控制** (脑暴 Spec、写 TDD 单元测试、系统化 Debug) | **跨 turn 的本地持久化任务数据库与卡口检查** (Goal 状态机、Findings 锁) |
| **外部依赖** | 重度（需 Node、npm 运行时，甚至用于视觉测试的 Playwright 等） | 中度（需 Node 脚本、嵌套子智能体运行等） | **零依赖（纯 Python 标准库实现）** |
| **QA 质量控制** | Playwright 视觉回归测试与 CI 门禁 | 测试驱动开发 (TDD) 红绿测试循环 | **缺陷驱动门禁** (必须在任务完工前关闭所有已提的 Review Findings) |
| **本地状态** | 无状态或依赖单次 Session 上下文 | 依赖单次 Session 运行期上下文 | **强状态持久化**（在工作目录 `.agy-fable5/` 下维护 JSON 库） |

### 为什么选择 FableAGY？
* **极致轻量，即开即用**：零依赖纯 Python 实现，在任意极简虚拟机和 CI 环境中无需安装任何 npm 包即可瞬间运行。
* **缺陷驱动门禁更务实**：对于 AI 写作、系统配置、复杂重构等难以编写单元测试的场景，TDD 摩擦力过大。FableAGY 通过捕捉缺陷（Findings）并在 Checkpoint 处精准拦截，提供了一条简单高效的品控卡口。
* **跨会话持久度高**：即便命令行重启或智能体上下文因过长而截断，本地 Goal 进度与 Findings 数据库依然保存完整，便于多轮迭代。

## 缘起与定位

FableAGY 的灵感与核心思想推导自 Claude Code 最新 **Fable 5** 模型的系统行为准则（System Guidelines）。

*   **从“声明式提示词”到“命令式工具链”**：在原始形态中，Fable 5 是作为 *声明式的系统提示词* 来引导 Claude 的上下文思维逻辑。FableAGY 则在 Antigravity 生态中将这些抽象的“大脑思维习惯”具象化翻译为了**“命令式的本地执行机制”**。通过在本地工作区引入持久化的 JSON 状态库（`goals.json` 和 `findings.json`）及一套命令行工具，FableAGY 实现了将“自然语言下的软性品控指令”强行落地为“由本地文件和门禁系统卡口拦截的硬性流程约束”。
*   **借鉴与适配**：本项目借鉴并适配了以下开源社区的探索与工作流思想：
    - `elder-plinius/CL4R1T4S` `ANTHROPIC/CLAUDE-FABLE-5.md` at commit `dc626fed52b06d687cdc812d51090c95ed03d575`.
    - `fivetaku/fablize` at commit `15912466994e71a234d18fe9c74b46a68fb6a07d`.
    - `itsinseong/value-for-fable` at commit `35a9bd27de961a49c343f41ac47c49114d51a328`.

## 认可

- FableAGY 已在 [sickn33/antigravity-awesome-skills#686](https://github.com/sickn33/antigravity-awesome-skills/pull/686) 中已收录。

## 许可证

AGPL-3.0-or-later。请参阅 `LICENSE`、`NOTICE` 和 `skills/agy-fable5/references/provenance.md`。
