"""贴边口径翻面验收。

在同一份越界样本上分别按贴下限、贴上限各跑一遍夹具，核对：

1. 任一越界样本在两种口径下交出的高拍档位截然不同；
2. 翻面后过矮侧两组与过高侧两组的成品档位整体对调
   （floor: 全部=合法下限档；ceil: 全部=合法上限档）；
3. 带内对照样本在两种口径下都原样放行，不被越界裁决牵连；
4. 结束后把口径文件恢复到验收前的值（冷启口径不被本验收偷偷改掉）。

本脚本只编排 scripts/run_clamp.sh 与 policies 口径文件，
仿真与综合工具链仍由 shell 脚本里的 iverilog/yosys 承担。
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harness import clamp_verify  # noqa: E402

POLICY_FILE = ROOT / "policies" / "active_duty_clamp.txt"
CLAMP_LOG = ROOT / "data" / "runs" / "clamp.log"
OOB_NAMES = {
    "oob_low_mild",
    "oob_low_severe",
    "oob_high_mild",
    "oob_high_severe",
}


def _write_policy(policy: str) -> None:
    POLICY_FILE.write_text(policy + "\n", encoding="utf-8")


def _run_clamp() -> None:
    proc = subprocess.run(
        ["sh", str(ROOT / "scripts" / "run_clamp.sh")],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=180,
    )
    if proc.returncode != 0:
        raise SystemExit(
            "run_clamp.sh 失败：\n" + (proc.stdout or "") + (proc.stderr or "")
        )


def main() -> int:
    original = POLICY_FILE.read_text(encoding="utf-8").strip() if POLICY_FILE.exists() else "floor"
    snapshots: dict[str, dict[str, dict]] = {}
    try:
        for policy in ("floor", "ceil"):
            _write_policy(policy)
            _run_clamp()
            if clamp_verify.active_policy() != policy:
                print(f"FLIP_FAIL 口径文件未生效：期望 {policy}")
                return 1
            cases = {c["name"]: c for c in clamp_verify.parse_cases(CLAMP_LOG.read_text(encoding="utf-8"))}
            snapshots[policy] = cases

        floor, ceil = snapshots["floor"], snapshots["ceil"]
        ok = True
        for name in sorted(OOB_NAMES):
            lo, hi = floor[name], ceil[name]
            if lo["eff"] == hi["eff"] or lo["highs"] == hi["highs"]:
                ok = False
                print(f"FLIP_FAIL {name}：两种口径下档位未区分（{lo['eff']} vs {hi['eff']}）")
            else:
                print(
                    f"flip {name}: floor 交 {lo['eff']} 档/{lo['highs']} 高拍，"
                    f"ceil 交 {hi['eff']} 档/{hi['highs']} 高拍"
                )

        floor_edge = {c["eff"] for n, c in floor.items() if n in OOB_NAMES}
        ceil_edge = {c["eff"] for n, c in ceil.items() if n in OOB_NAMES}
        if floor_edge != {clamp_verify.DUTY_MIN}:
            ok = False
            print(f"FLIP_FAIL 贴下限口径越界档位未统一到 {clamp_verify.DUTY_MIN}：{sorted(floor_edge)}")
        if ceil_edge != {clamp_verify.DUTY_MAX}:
            ok = False
            print(f"FLIP_FAIL 贴上限口径越界档位未统一到 {clamp_verify.DUTY_MAX}：{sorted(ceil_edge)}")
        if floor_edge == ceil_edge:
            ok = False
            print("FLIP_FAIL 翻面后过矮侧与过高侧样本档位未对调")
        else:
            print(
                f"flip 对调成立：越界成品 {sorted(floor_edge)} -> {sorted(ceil_edge)}，"
                "过矮侧与过高侧两组整体换边"
            )

        for name in ("inband_lit",):
            if floor[name]["eff"] != floor[name]["duty_in"] or ceil[name]["eff"] != ceil[name]["duty_in"]:
                ok = False
                print(f"FLIP_FAIL {name}：带内对照被越界裁决牵连")
            else:
                print(f"flip {name}：带内对照两种口径均原样 {floor[name]['eff']} 档")

        print("FLIP_PASS" if ok else "FLIP_FAIL")
        return 0 if ok else 1
    finally:
        _write_policy(original)
        # 恢复冷启口径头文件，保证系统看到的仍是验收前那套规则
        subprocess.run(
            ["sh", str(ROOT / "scripts" / "gen_clamp_policy.sh")],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=60,
        )


if __name__ == "__main__":
    raise SystemExit(main())
