#!/bin/sh
# 翻转占空越界贴边口径：floor <-> ceil。
# 只改 policies/active_duty_clamp.txt 这一份事实源，随后由 run_clamp.sh
# 重新生成 rtl/active_clamp.vh，冷启后依旧沿用文件里的同一套规则。
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
POLICY_FILE="$ROOT/policies/active_duty_clamp.txt"
CUR="$(tr -d '[:space:]' < "$POLICY_FILE" 2>/dev/null | tr 'A-Z' 'a-z')"
if [ "$CUR" = "ceil" ]; then
    NEXT="floor"
else
    NEXT="ceil"
fi
printf '%s\n' "$NEXT" > "$POLICY_FILE"
echo "clamp policy flipped: $CUR -> $NEXT"
