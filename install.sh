#!/usr/bin/env bash
# 安装 second-world-poster 到本地 skills 目录。
# 用法: bash install.sh [目标父目录] [--force]
set -euo pipefail

SKILL_NAME="second-world-poster"        # 目标目录名固定，不跟着源目录名走
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FORCE=0
DEST=""

for arg in "$@"; do
  case "$arg" in
    --force) FORCE=1 ;;
    -h|--help) echo "用法: bash install.sh [目标父目录] [--force]"; exit 0 ;;
    -*) echo "未知参数: $arg" >&2; exit 2 ;;
    *) DEST="$arg" ;;
  esac
done

if [ -z "$DEST" ]; then
  if [ -d "$HOME/.hermes/skills" ]; then
    DEST="$HOME/.hermes/skills"
  elif [ -d "$HOME/.claude/skills" ]; then
    DEST="$HOME/.claude/skills"
  else
    DEST="$HOME/.hermes/skills"
  fi
fi

mkdir -p "$DEST"
TARGET="$DEST/$SKILL_NAME"

# 守卫一：源与目标是同一目录（在装好的目录里重跑 installer）
SRC_REAL="$(realpath -m "$SRC")"
TGT_REAL="$(realpath -m "$TARGET")"
if [ "$SRC_REAL" = "$TGT_REAL" ]; then
  echo "skip: 源目录与目标目录相同 ($TARGET)，已就地安装，无需重复操作"
  exit 0
fi

# 守卫二：互相嵌套
case "$TGT_REAL/" in
  "$SRC_REAL"/*) echo "skip: 目标目录位于源目录内部，拒绝执行"; exit 0 ;;
esac
case "$SRC_REAL/" in
  "$TGT_REAL"/*) echo "skip: 源目录位于目标目录内部，拒绝执行"; exit 0 ;;
esac

# 缺席检查
for f in SKILL.md references/prompt-template.md scripts/generate_poster.py; do
  if [ ! -e "$SRC/$f" ]; then
    echo "error: 源目录缺少 $f，下载不完整" >&2
    exit 1
  fi
done

if [ -e "$TARGET" ]; then
  if [ "$FORCE" -eq 1 ]; then
    echo "覆盖: $TARGET（--force 指定，本地改动会丢）"
    rm -rf "$TARGET"
  else
    echo "skip: $TARGET 已存在（要覆盖加 --force）"
    echo "ok 0 / skip 1"
    exit 0
  fi
fi

mkdir -p "$TARGET"
cp -R "$SRC/SKILL.md" "$SRC/references" "$SRC/scripts" "$TARGET"/
[ -f "$SRC/LICENSE" ] && cp "$SRC/LICENSE" "$TARGET"/
find "$TARGET" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true

echo "ok: 已安装到 $TARGET"
echo "ok 1 / skip 0"
echo
echo "验证: python3 \"$TARGET/scripts/generate_poster.py\" --help"
echo "不联网试跑: python3 \"$TARGET/scripts/generate_poster.py\" --input <图片> --provider dry-run"
