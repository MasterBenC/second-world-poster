# second-world-poster

把一张普通照片变成 3:4 竖版艺术海报：上半部是你拍的照片，下半部是象牙色纸面上的极简黑色手绘世界，两者在分界线上真实接续——照片里的水波继续流成手绘涟漪，树枝伸进纸面变成待挂的叶子，并在旁边留一句手写英文旁白。

给任何支持 skill 的 Agent（Hermes / Claude Code 等）用，也支持脱离 Agent 用脚本直接调 API。

## 里面有什么

| 文件 | 是什么 |
|---|---|
| `SKILL.md` | 技能本体：构图规则、视觉连续性要求、生成前自检、禁止项 |
| `references/prompt-template.md` | 完整中文提示词模板，可直接喂任何多模态生图 API |
| `scripts/generate_poster.py` | 命令行脚本，零第三方依赖，支持 Gemini / OpenAI 兼容接口 / dry-run |

## 最快用法

**方式一：给 Agent 装**（装完直接说「用第二个世界做这张」并把照片发过去）

把下面这句话发给你的 Agent：

```
读 https://raw.githubusercontent.com/MasterBenC/second-world-poster/main/AGENT_INSTALL.md 并按里面的步骤安装。
```

**方式二：直接跑脚本**

```bash
git clone git@github.com:MasterBenC/second-world-poster.git
export GEMINI_API_KEY=你的key
python3 second-world-poster/scripts/generate_poster.py \
  --input ~/photos/city.jpg \
  --output ~/out/poster.png \
  --provider gemini
```

不联网先看提示词长什么样（不花额度）：

```bash
python3 second-world-poster/scripts/generate_poster.py --input ~/photos/city.jpg --provider dry-run
```

OpenAI 兼容接口（含中转站）：

```bash
export OPENAI_API_KEY=你的key
python3 second-world-poster/scripts/generate_poster.py \
  --input ~/photos/city.jpg --output ~/out/poster.png \
  --provider openai --api-base https://api.openai.com --model gpt-image-1
```

## 共同遵守的判断

这套 rules 之所以有效，靠的是三条硬约束，不是靠 prompt 写得长：

1. **上下必须共享同一个空间结构**——跨线的元素位置、方向、轮廓、透视都要接得上，同一物体不许复制一份到下面。
2. **创意必须来自这张照片**——不许套「撕纸」「卷纸」「悬浮相框」这类万能模板，也不许反复用梯子、剪刀、拉绳当道具。
3. **收手**——不加标题排版、不加边框、不加鸡汤文案，人物 0 到 3 个就够。

细节和自检清单在 `SKILL.md`。

## 依赖

- Python 3.9+（脚本只用标准库）
- `GEMINI_API_KEY` 或 `OPENAI_API_KEY`（按你选的 provider）

## 许可

MIT，见 `LICENSE`。
