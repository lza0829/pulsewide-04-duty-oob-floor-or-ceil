#!/bin/sh
# 占空越界贴边口径生成器：读 policies/active_duty_clamp.txt（floor|ceil），
# 落成 rtl/active_clamp.vh 供 duty_clamp.v 与仿真/综合共同读取。
# 口径只存在文本文件里：冷启后重跑本脚本即恢复同一套贴边规则。
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
POLICY_FILE="$ROOT/policies/active_duty_clamp.txt"
OUT="$ROOT/rtl/active_clamp.vh"

if [ ! -f "$POLICY_FILE" ]; then
    POLICY="floor"
else
    POLICY="$(tr -d '[:space:]' < "$POLICY_FILE" | tr 'A-Z' 'a-z')"
fi

case "$POLICY" in
    ceil)
        DEFINE="\`define DUTY_CLAMP_CEIL 1"
        LABEL="ceil"
        ;;
    floor|*)
        DEFINE="\`define DUTY_CLAMP_FLOOR 1"
        LABEL="floor"
        ;;
esac

cat > "$OUT" <<EOF
// 本文件由 scripts/gen_clamp_policy.sh 按 policies/active_duty_clamp.txt 生成，勿手改
\`ifndef ACTIVE_CLAMP_VH
\`define ACTIVE_CLAMP_VH
$DEFINE
\`define DUTY_CLAMP_POLICY "$LABEL"
\`endif
EOF
echo "clamp policy generated: $LABEL"
