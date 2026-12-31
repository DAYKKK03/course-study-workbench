# Course Study Workbench · 通用课程复习工作台

一个面向**任意学科**的 Agent Skill，将你指定的课程资料（课件、讲义、笔记、逐字稿、练习题等）整理为**可离线打开的单文件交互复习页（`复习页.html`）**与**配套 Markdown 复习手卡（`复习手卡.md`）**。

本仓库采用单 Skill 标准根目录布局，既适合人类直接浏览与体验样例，也可直接被 Agent Skill 工具安装使用。

## 核心特点

- **适用任意学科**：不绑定特定课程或领域，自然科学、基础数学、人文社科、工程技术或专业备考资料均可按原资料的语言与章节结构整理。
- **出处可溯源与冲突如实保留**：每张知识卡、每道题与每条自评要点均标注出处；面对多份材料之间的矛盾、缺失答案或依据不足之处，归入 `gaps`（待核对项）展示，不强行编造结论或据此出题。
- **纯离线、零联网、零内置 API 配置**：渲染脚本仅使用 Python 3.9+ 标准库，无第三方依赖；生成的单文件 HTML 启用了严格的 `Content-Security-Policy`（`default-src 'none'`），不包含外部字体、外部脚本、网络请求、账号信息或任何模型 API 地址。
- **按课隔离的本地进度**：学习进度、错题本状态、讲解草稿与自评勾选仅保存在当前浏览器的 `localStorage` 中，存储键包含 `course_id` 与内容版本哈希，不同课程互不干扰。

## 职责边界：Agent 读取提炼 vs. 离线脚本渲染

为了保证可审计性与纯离线运行，工作流明确拆分为两个阶段：

1. **Agent 读取与提炼阶段（见 [SKILL.md](SKILL.md)）**：由 Agent 读取用户指定的原始资料（文档、讲义、笔记、逐字稿、练习题等），提取知识卡、出处定位、单选题、开放讲解自评要点与来源冲突，按 [assets/course.json](assets/course.json) 结构生成 UTF-8 编码的 `知识单元.json`。
2. **脚本离线渲染阶段（见 [scripts/render.py](scripts/render.py)）**：渲染脚本**只校验并渲染结构化 JSON**，基于 [assets/page.html](assets/page.html) 生成独立的 `复习页.html` 与 `复习手卡.md`。脚本和生成的网页**不解析 PDF、音视频等原始文件**，也**不内置自动 AI 判分**：
   - 单选题按预设答案即时反馈，答错自动进入「错题本」，再次答对后移出；
   - 开放讲解题由学习者填写思路后对照出处可核对的自评要点自行检查（如需费曼口述点评，可将草稿另行发给外部 Agent 对照原文反馈）。

## 仓库结构

```text
course-study-workbench/
├── SKILL.md                    # Agent Skill 主指令与校验规范
├── README.md                   # 项目说明与使用指南
├── LICENSE                     # MIT License
├── assets/
│   ├── course.json             # 空白课程知识单元 JSON 模板
│   └── page.html               # 离线单文件交互复习页 HTML 模板
├── scripts/
│   └── render.py               # Python 标准库离线校验与渲染脚本
└── examples/
    ├── README.md               # 双学科样例体验与复现说明
    ├── 自然观察/                # 单份资料样例（冷杯外的水珠）
    │   ├── 观察笔记.md
    │   ├── 知识单元.json
    │   ├── 复习页.html
    │   └── 复习手卡.md
    └── 基础数学/                # 多文件含来源冲突样例（长方形的周长与面积）
        ├── 方格讲义.md
        ├── 材料补记.md
        ├── 知识单元.json
        ├── 复习页.html
        └── 复习手卡.md
```

## 快速体验双学科样例

克隆或下载仓库后，无需联网、无需启动本地服务器，直接用现代浏览器打开以下任意 HTML 文件即可体验完整交互（知识卡、小测、错题本、讲一讲、本地进度恢复与跨课隔离）：

- **自然观察（单份资料样例）**：打开 [examples/自然观察/复习页.html](examples/自然观察/复习页.html)，对照手卡 [examples/自然观察/复习手卡.md](examples/自然观察/复习手卡.md)
- **基础数学（多文件含来源冲突样例）**：打开 [examples/基础数学/复习页.html](examples/基础数学/复习页.html)，对照手卡 [examples/基础数学/复习手卡.md](examples/基础数学/复习手卡.md)

更详细的样例拆解与核对步骤见 [examples/README.md](examples/README.md)。

## 作为 Agent Skill 安装与使用

### 安装方式

本仓库根目录包含 `SKILL.md`、`assets/` 与 `scripts/`，可直接克隆到你的 Agent Skill 目录中，例如：

```sh
git clone https://github.com/DAYKKK03/course-study-workbench.git ~/.agents/skills/course-study-workbench
```

如果你使用的是其他遵循 Agent Skills 目录规范的工具，也可将其放入对应的 skills 目录（如 `~/.claude/skills/course-study-workbench` 或 `~/.codex/skills/course-study-workbench`）。

### 常见触发方式

安装后，在对话中指定资料文件夹或文件，例如：

- “用这份讲义带我复习”
- “把这个文件夹做成知识卡和练习”
- “按这几页给我出题并标出处”

Agent 会按 [SKILL.md](SKILL.md) 读取可读材料、整理 `知识单元.json`，并调用 `scripts/render.py` 生成离线复习页与复习手卡。

## 手动运行离线渲染脚本

需要 **Python 3.9 或更高版本**（仅使用标准库，无需 `pip install`）。

在仓库根目录运行：

```sh
python3 scripts/render.py "<知识单元.json路径>" "<新的输出目录>"
```

为避免覆盖已有成品，当输出目录中已存在 `复习页.html` 或 `复习手卡.md` 时，脚本会拒绝覆盖并提示更换输出目录。

你可以直接用仓库自带的两份样例 JSON 复现渲染结果：

```sh
python3 scripts/render.py "examples/自然观察/知识单元.json" "tmp-nature-out"
python3 scripts/render.py "examples/基础数学/知识单元.json" "tmp-math-out"
```

成功运行后，输出目录内会生成：
- `复习页.html`：独立可离线打开的交互复习网页
- `复习手卡.md`：包含练习题、知识卡、答案与理由、讲解自评要点和待核对项的 Markdown 手卡

## 许可协议

本项目基于 [MIT License](LICENSE) 开源。
