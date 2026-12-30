# ZZZ Desktop Pets LLM（德蕾琪娜 & Fairy 离线 4B 桌宠大模型）

面向桌面宠物与本地 AI 管家的 **2 个独立合并 `GGUF Q6_K` 离线大模型**，基于 `unsloth/Qwen3.5-4B` 底座、由 `Qwen4-35B-A3B` 两阶段人设蒸馏 + **v2 DPO** 偏好对齐而成。

- **开箱即用**：下载合并即可直接导入 **LM Studio / llama.cpp**，无需显卡也可在核显或 CPU 上流畅运行（单模型约 **3.32 GiB**，运行时内存约 **4.6–4.8 GB**）。
- **100% 纯净 JSON 输出**：强制关闭 `<think>`，零思维链泄漏，可直接驱动桌宠表情、动作与工具调用前端。
- **双角色物理隔离**：德蕾琪娜（傲娇护短总务官）与 Fairy（理性毒舌 AI 管家）各自独立训练、独立权重、零串台。

---

## 模型与实测表现

在 `AMD Ryzen AI 9 HX 470 + Radeon 890M (Vulkan)` 上实测（30 题独立留出集 + `Qwen4-35B-A3B` 盲评）：

| 模型 ID | 角色 | 版本 | 体积 (`Q6_K`) | 纯 JSON 通过率 | `<think>` 泄漏 | 真实串台 | 盲评均分 | 速度 / 峰值内存 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`my-dracaene`** | 德蕾琪娜（《绝区零》） | v2 DPO | `3.318 GiB` | **100.0%** (`30/30`) | `0` | `0` | **8.60 / 10**（min `8.0`, `28/30 ≥8.5`） | `19.24 tok/s` / `4.58 GB` |
| **`my-fairy`** | Fairy（《绝区零》） | v2 DPO | `3.318 GiB` | **100.0%** (`30/30`) | `0` | `0` | **8.37 / 10**（min `7.5`, `24/30 ≥8.5`） | `17.25 tok/s` / `4.80 GB` |

### 实测输出样例

**`my-dracaene`（`"早安啊，小德蕾，昨晚没睡好有点困……"`）**
```json
{"mood": "别扭", "action": "猛地从账本中抬起头，呆毛竖了又竖，耳尖微微泛红，别过脸轻哼了一声", "reply": "哼，你倒是会说——小德蕾？喂，我可没说过自己那么短……算了。困就对了，昨晚是不是又熬夜看《星徽骑士》……"}
```

**`my-fairy`（`"我风扇转得像直升机"`）**
```json
{"tone": "毒舌", "tool_intent": "system_status", "reply": "主人，根据本机实时采集的传感器数据——CPU占用率飙升至92.3%，内存使用已达89%。您现在听到的不是直升机，是您电脑在为您播放《毁灭世界倒计时》BGM。建议立刻打开任务管理器看看是哪个进程在偷吃资源。以主人的拖延习惯猜，大概率又是某个后台程序在偷偷跑。"}
```

---

## 3 步快速开始

### 第 1 步：克隆仓库
```bash
git clone https://github.com/yuluo-zero/zzz-desktop-pets-llm.git
cd zzz-desktop-pets-llm
```

### 第 2 步：一键下载并自动合并模型（纯 Python 标准库，零额外依赖）
因 GitHub Releases 单文件上限为 2 GiB，每个模型拆分为 2 个约 `1.66 GiB` 的分卷。脚本会自动下载、校验分卷 SHA256、合并为完整 `.gguf`、校验总 SHA256 并清理分卷：

```bash
# 下载全部 2 个模型（约 6.64 GiB）
python scripts/download_models.py

# 或只下载其中一个
python scripts/download_models.py --model dracaene
python scripts/download_models.py --model fairy

# 国内网络可选镜像前缀加速
python scripts/download_models.py --mirror https://ghproxy.net/
```

<details>
<summary>手动下载与合并方式</summary>

前往 [Releases v1.0.0](https://github.com/yuluo-zero/zzz-desktop-pets-llm/releases/tag/v1.0.0) 下载对应分卷和 `SHA256SUMS.txt` 后合并：

- **Windows (CMD)**：
  ```cmd
  copy /b my-dracaene-q6_k.gguf.part01+my-dracaene-q6_k.gguf.part02 models\my-dracaene-q6_k.gguf
  copy /b my-fairy-q6_k.gguf.part01+my-fairy-q6_k.gguf.part02 models\my-fairy-q6_k.gguf
  ```
- **Linux / macOS**：
  ```bash
  cat my-dracaene-q6_k.gguf.part01 my-dracaene-q6_k.gguf.part02 > models/my-dracaene-q6_k.gguf
  cat my-fairy-q6_k.gguf.part01 my-fairy-q6_k.gguf.part02 > models/my-fairy-q6_k.gguf
  ```

</details>

### 第 3 步：导入 LM Studio 或命令行体验

1. 打开 **LM Studio** → **Local Models**，添加本仓库的 `models/` 目录。
2. 对照 [`models/lm_studio_presets.json`](models/lm_studio_presets.json) 配置参数（**务必关闭 Thinking**）：

| 参数 | `my-dracaene` / `my-fairy` |
| :--- | :--- |
| `enable_thinking` | **`false`（关闭！）** |
| `temperature` | `0.75` |
| `top_p` | `0.92` |
| `repeat_penalty` | `1.12` |
| `context_length` | `4096` |
| `max_tokens` | `512` |
| Structured Output | 可选绑定 `lm_studio_presets.json` 中的 `json_schema` |

3. 启动 LM Studio Local Server（默认 `http://127.0.0.1:1234/v1`）后，可用自带客户端直接对话或输出纯 JSON 给桌宠前端：

```bash
pip install -r requirements.txt

# 交互式多轮对话
python tools/chat_pet.py --pet dracaene
python tools/chat_pet.py --pet fairy

# 单句纯 JSON 模式（供桌宠前端调用）
python tools/chat_pet.py --pet fairy --prompt "凌晨两点了，再玩十分钟" --json --strict-schema
```

---

## 桌宠前端 JSON 协议

- **德蕾琪娜 (`DracaeneReply`)**：
  ```json
  {"mood": "string (1-32)", "action": "string (1-120)", "reply": "string (1-600)"}
  ```
- **Fairy (`FairyReply`)**：
  ```json
  {"tone": "string (1-32)", "tool_intent": "enum", "reply": "string (1-600)"}
  ```
  `tool_intent` 支持：`none`, `set_reminder`, `create_todo`, `check_schedule`, `system_status`, `power_monitor`, `file_search`, `app_launch`, `focus_timer`, `code_debug`, `weather_brief`, `sleep_guard`, `note_capture`。

---

## 目录结构

```text
.
├── config/schemas.py              # Pydantic 严格 JSON 校验（DracaeneReply / FairyReply）
├── eval/benchmark_pets.json       # 独立留出集评测指标
├── eval/ab_samples_pets.json      # 底座 vs 蒸馏版同题对照样例
├── models/lm_studio_presets.json  # LM Studio 推荐 System Prompt / 参数 / JSON Schema
├── scripts/download_models.py     # 零依赖分卷下载、校验、合并脚本
├── tools/lm_client.py             # LM Studio OpenAI 兼容 API 客户端
├── tools/chat_pet.py              # 交互式 CLI / 单句 JSON 调用工具
├── LICENSE                        # Apache-2.0
└── requirements.txt
```

---

## English Quick Start

Two standalone 4B `Q6_K` offline desktop-pet GGUF models distilled from `Qwen4-35B-A3B` onto `unsloth/Qwen3.5-4B` (2-stage persona SFT + DPO). Both output 100% pure JSON with zero `<think>` leakage (~3.32 GiB each, ~4.6–4.8 GB RAM).

```bash
git clone https://github.com/yuluo-zero/zzz-desktop-pets-llm.git
cd zzz-desktop-pets-llm
python scripts/download_models.py          # auto-downloads, verifies SHA256 & merges parts
pip install -r requirements.txt
python tools/chat_pet.py --pet dracaene    # requires LM Studio Local Server on :1234
```

Import `models/*.gguf` into LM Studio and disable Thinking (`enable_thinking: false`, `temperature: 0.75`, `top_p: 0.92`, `repeat_penalty: 1.12`).

---

## 开源协议与免责声明

- 本仓库代码与衍生模型权重采用 **Apache License 2.0** 协议（与底座模型 `Qwen3.5-4B` 保持一致）。
- **非商用同人声明**：德蕾琪娜（Dracaene）与 Fairy 角色形象及世界观设定版权归 **HoYoverse / miHoYo（《绝区零》Zenless Zone Zero）** 所有；本项目为个人学习与开源技术交流性质的非商用同人二创，与官方无任何隶属或授权关系。
