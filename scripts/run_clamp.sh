#!/bin/sh
set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/data/runs"
mkdir -p "$OUT"
cd "$ROOT"
# 先按口径文件生成 active_clamp.vh，保证冷启后仍是同一套贴边规则
"$ROOT/scripts/gen_clamp_policy.sh"
RTL="rtl/period_counter.v rtl/duty_compare.v rtl/duty_clamp.v rtl/deadtime_insert.v rtl/edge_stamp.v rtl/mid_reload.v rtl/dual_channel.v rtl/fault_sticky.v rtl/batch_pack.v rtl/pwm_shaper.v rtl/pwm_top.v"
iverilog -g2012 -I rtl -o "$OUT/clamp.vvp" $RTL tb/tb_pwm_clamp.v
vvp "$OUT/clamp.vvp" | tee "$OUT/clamp.log"
grep -q "TB_PASS" "$OUT/clamp.log"
# 按当前贴边口径核对四组越界样本与带内对照样本
python3 -I "$ROOT/harness/clamp_verify.py" "$OUT/clamp.log"
echo "CLAMP_PASS" | tee -a "$OUT/clamp.log"
