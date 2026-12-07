# 安装 second-world-poster（给 Agent 执行）

你是被要求安装这个技能的 Agent。按编号顺序执行，每步都给出判断和命令；不要跳步，不要凭记忆编造文件内容。

## 1. 判断目标目录

先探测宿主环境，按表格选目录：

| 情况 | 目标目录 |
|---|---|
| 目录 `~/.hermes/skills/` 存在 | `~/.hermes/skills/` |
| 否则 `~/.claude/skills/` 存在 | `~/.claude/skills/` |
| 都不存在，但用户用的是 Hermes | `~/.hermes/skills/`（手动创建） |
| 都不存在，且这个 Agent 不支持 skills | 不要装成 skill：把 `SKILL.md` 当只读知识库文档收进用户的资料目录，并在回复里说明「已作为文档收录，未注册为技能」 |

技能目录名固定为 **`second-world-poster`**。不要跟着下载下来的目录名走（解压常得到 `second-world-poster-main` 一类带动版本尾巴的名字）。

探测命令：

```bash
for d in ~/.hermes/skills ~/.claude/skills; do [ -d "$d" ] && echo "FOUND $d"; done
```

## 2. 取得文件（三个来源，按顺序试）

优先直接 clone：

```bash
git clone --depth 1 https://github.com/MasterBenC/second-world-poster.git /tmp/swp-src \
 || git clone --depth 1 git@github.com:MasterBenC/second-world-poster.git /tmp/swp-src
```

直连失败就用镜像（GitHub 慢或被墙时）：

```bash
curl -fL -o /tmp/swp.tar.gz https://codeload.github.com/MasterBenC/second-world-poster/tar.gz/refs/heads/main \
  && mkdir -p /tmp/swp-src && tar xzf /tmp/swp.tar.gz -C /tmp/swp-src --strip-components=1
```

镜像再失败时尝试：`https://ghfast.top/https://github.com/MasterBenC/second-world-poster/archive/refs/heads/main.tar.gz`

三个都失败 → **停手**，如实告诉用户网络不通、需要代理或手动下载，不要自己写一份「差不多的」文件顶上。

## 3. 复制到技能目录

```bash
DEST=~/.hermes/skills            # 按第 1 步的结论替换
TARGET="$DEST/second-world-poster"
[ -e "$TARGET" ] && echo "EXISTS"   # 已存在就停：默认不覆盖
mkdir -p "$TARGET"
cp -R /tmp/swp-src/SKILL.md /tmp/swp-src/references /tmp/swp-src/scripts /tmp/swp-src/LICENSE "$TARGET"/
```

规则：

- **默认不覆盖**已存在的同名技能。用户明说 `--force` 或「覆盖」时才替换，替换前先告知会丢掉本地改动。
- 也可以直接跑仓库里的安装器：`bash /tmp/swp-src/install.sh [目标父目录] [--force]`。

## 4. 依赖

脚本只用 Python 3 标准库，通常什么都不用装。只探测，缺了才装：

```bash
python3 -c 'import sys; assert sys.version_info >= (3,9), sys.version' && echo "python OK"
```

需要联网生图时，密钥从环境变量读，**不要写进任何文件**：

- `GEMINI_API_KEY`（Gemini 通道）
- `OPENAI_API_KEY`（OpenAI 兼容通道，可配 `--api-base` 指向中转）

没有密钥也能验证安装：`--provider dry-run` 只打印提示词，不联网不花钱。有 PEP 668 报错时用 venv，**禁止** `--break-system-packages`。

## 5. 验证

```bash
python3 "$TARGET/scripts/generate_poster.py" --help | head -5
python3 "$TARGET/scripts/generate_poster.py" --input <任意一张本地图片> --provider dry-run | head -20
```

预期：第一条打印 usage 与参数列表；第二条输出 JSON，含 `"aspect_ratio": "3:4"` 和 `"prompt_chars"`（约 2400 以上）。克隆的副本里 `SKILL.md`、`references/prompt-template.md`、`scripts/generate_poster.py`、`LICENSE` 四个文件都应存在。

## 6. 回报格式（四条封顶，不要日志流水账）

1. 装到哪个目录（绝对路径）
2. 成功 / 跳过（已存在 / 无权限）
3. 依赖情况（是否装了东西，Python 版本）
4. 抽验结果（`--help` 与 dry-run 是否通过）

装完告诉用户怎么用一句话：「把照片发我，说『用第二个世界做这张』」。别再解释内部规则。
