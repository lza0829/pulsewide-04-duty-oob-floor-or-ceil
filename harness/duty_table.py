from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DUTY_MIN = 2
DUTY_MAX = 12


def duty_rows() -> list[list[str]]:
    rows = []
    for line in (ROOT / "data" / "fixtures" / "duty_expect.txt").read_text(
        encoding="utf-8"
    ).splitlines():
        if not line.strip():
            continue
        parts = line.split()
        rows.append(parts if len(parts) >= 2 else [line, "-"])
    return rows or [["period=16", "duty=6"]]


def dead_rows() -> list[list[str]]:
    rows = []
    for line in (ROOT / "data" / "fixtures" / "dead_cases.txt").read_text(
        encoding="utf-8"
    ).splitlines():
        if line.strip():
            rows.append(line.split(maxsplit=1) if " " in line else [line, ""])
    return rows


def active_policy() -> str:
    p = ROOT / "policies" / "active_duty_clamp.txt"
    raw = p.read_text(encoding="utf-8").strip().lower() if p.exists() else "floor"
    return "ceil" if raw == "ceil" else "floor"


def clamp_edge() -> int:
    return DUTY_MAX if active_policy() == "ceil" else DUTY_MIN


def clamp_policy_label() -> str:
    return "贴上限可交" if active_policy() == "ceil" else "贴下限可交"


# 四组越界样本（轻微/严重 × 偏矮/偏高）+ 带内对照，与 tb_pwm_clamp 同源
CLAMP_SAMPLES = [
    ("inband_lit", 6, "带内对照"),
    ("oob_low_mild", 1, "轻微越界·偏矮侧"),
    ("oob_low_severe", 0, "严重越界·偏矮侧"),
    ("oob_high_mild", 13, "轻微越界·偏高侧"),
    ("oob_high_severe", 255, "严重越界·偏高侧"),
]


def clamp_rows() -> list[list[str]]:
    """占空对照页的越界裁决表：有效高拍档位与可交付标记。"""
    edge = clamp_edge()
    rows: list[list[str]] = []
    for name, duty_in, note in CLAMP_SAMPLES:
        if duty_in < DUTY_MIN or duty_in > DUTY_MAX:
            eff = edge
            verdict = f"越界→{edge}档（{clamp_policy_label()}）"
        else:
            eff = duty_in
            verdict = "带内原样放行"
        rows.append([note, f"写入{duty_in}", f"有效{eff}高拍", "可交付", verdict])
    return rows
