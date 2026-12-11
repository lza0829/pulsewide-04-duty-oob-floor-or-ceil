"""占空越界贴边核对器。

解析 tb_pwm_clamp 留下的 clamp.log，按 policies/active_duty_clamp.txt 的
贴边口径核对：

* 合法带内对照样本：有效档位原样放行，高拍数随占空设定；
* 四组越界样本（轻微/严重 × 偏矮/偏高）：同一条贴边规则前后统一；
  贴下限口径必须全部落到合法下限档，贴上限口径必须全部落到合法上限档；
* 任何样本都必须可交付，不允许整圈留白（单圈高拍数为 0）。
退出码非 0 即裁决不过，供 run_clamp.sh 直接采用。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DUTY_MIN = 2
DUTY_MAX = 12

CASE_RE = re.compile(
    r"CASE name=(?P<name>\S+) duty_in=(?P<duty_in>\d+) oob=(?P<oob>[01]) "
    r"low=(?P<low>[01]) high=(?P<high>[01]) eff=(?P<eff>\d+) "
    r"highs=(?P<highs>\d+) deliver=(?P<deliver>[01]) policy=(?P<policy>\w+)"
)


def active_policy() -> str:
    p = ROOT / "policies" / "active_duty_clamp.txt"
    raw = p.read_text(encoding="utf-8").strip().lower() if p.exists() else "floor"
    return "ceil" if raw == "ceil" else "floor"


def parse_cases(log_text: str) -> list[dict]:
    cases = []
    for line in log_text.splitlines():
        m = CASE_RE.search(line)
        if m:
            cases.append(
                {
                    "name": m.group("name"),
                    "duty_in": int(m.group("duty_in")),
                    "oob": m.group("oob") == "1",
                    "low": m.group("low") == "1",
                    "high": m.group("high") == "1",
                    "eff": int(m.group("eff")),
                    "highs": int(m.group("highs")),
                    "deliver": m.group("deliver") == "1",
                    "policy": m.group("policy"),
                }
            )
    return cases


def verify(log_path: Path) -> tuple[bool, list[str]]:
    policy = active_policy()
    edge = DUTY_MAX if policy == "ceil" else DUTY_MIN
    opposite = DUTY_MIN if policy == "ceil" else DUTY_MAX
    lines = [f"贴边口径：{'贴上限可交' if policy == 'ceil' else '贴下限可交'}（合法档 {DUTY_MIN}-{DUTY_MAX}）"]
    ok = True

    cases = parse_cases(log_path.read_text(encoding="utf-8", errors="replace"))
    expected_names = {
        "inband_lit",
        "oob_low_mild",
        "oob_low_severe",
        "oob_high_mild",
        "oob_high_severe",
    }
    if {c["name"] for c in cases} != expected_names:
        lines.append("越界夹具样本不齐，四组越界样本与带内对照必须全部复现")
        return False, lines

    for c in cases:
        if c["policy"] != policy:
            ok = False
            lines.append(f"{c['name']}：仿真口径 {c['policy']} 与口径文件 {policy} 脱节")
        if not c["deliver"]:
            ok = False
            lines.append(f"{c['name']}：可交付标记熄灭，成品被拒付")
        if c["highs"] == 0:
            ok = False
            lines.append(f"{c['name']}：整圈留白，没有交出任何高拍")
        if not c["oob"]:
            # 带内对照：档位原样，不被越界裁决牵连
            if c["eff"] != c["duty_in"]:
                ok = False
                lines.append(f"{c['name']}：带内样本被改写（in={c['duty_in']} eff={c['eff']}）")
            elif c["highs"] != c["duty_in"]:
                ok = False
                lines.append(f"{c['name']}：带内高拍数 {c['highs']} 未对上设定 {c['duty_in']}")
            else:
                lines.append(f"{c['name']}：带内照原样放行，高拍 {c['highs']}，亮绿")
        else:
            want_side = "low" if c["duty_in"] < DUTY_MIN else "high"
            side_ok = (c["low"] and want_side == "low") or (c["high"] and want_side == "high")
            if not side_ok:
                ok = False
                lines.append(f"{c['name']}：越界侧判定不对（in={c['duty_in']}）")
            # 统一贴边：四组越界样本必须全部等于同一合法边档
            if c["eff"] != edge:
                ok = False
                lines.append(
                    f"{c['name']}：未贴到{('上限' if policy == 'ceil' else '下限')}档 "
                    f"{edge}，实际 eff={c['eff']}"
                )
            elif c["highs"] != edge:
                ok = False
                lines.append(f"{c['name']}：档位 {edge} 与实交高拍数 {c['highs']} 不一致")
            elif c["eff"] == opposite:
                ok = False
                lines.append(f"{c['name']}：错把对面边档 {opposite} 当成品")
            else:
                lines.append(
                    f"{c['name']}：越界 in={c['duty_in']} 统一贴到 {edge} 档，高拍 {c['highs']}"
                )

    # 同口径下四组越界样本的成品档位必须完全一致
    oob_effs = {c["eff"] for c in cases if c["oob"]}
    if oob_effs != {edge}:
        ok = False
        lines.append(f"四组越界样本贴边不统一：{sorted(oob_effs)}，应全部为 {edge}")

    lines.append("CLAMP_VERIFY_PASS" if ok else "CLAMP_VERIFY_FAIL")
    return ok, lines


def main(argv: list[str]) -> int:
    log_path = Path(argv[1]) if len(argv) > 1 else ROOT / "data" / "runs" / "clamp.log"
    ok, lines = verify(log_path)
    for ln in lines:
        print(ln)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
