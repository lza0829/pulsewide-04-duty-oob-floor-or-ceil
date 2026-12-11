# 占空越界贴边规则

## 合法带与贴边口径

- 占空参数（单圈高拍档位）合法带：`PWM_DUTY_MIN=2` ～ `PWM_DUTY_MAX=12`
  （见 `rtl/pwm_params.vh`，周期固定 16 拍）。
- 带内样本原样放行，既有夹具与波形不变，照常亮绿。
- 越界样本由 `rtl/duty_clamp.v` 统一裁决，两套口径二选一：
  - **贴下限可交（floor，缺省）**：任意越界（偏矮/偏高、轻微/严重）后的高拍集合
    必须等于合法下限档 2，不得交上限档，也不得整圈留白拒付；
  - **贴上限可交（ceil）**：任意越界后的高拍集合必须等于合法上限档 12，
    不得拿合法下限档充当成品。
- 同一份越界样本在 floor / ceil 下交出的档位截然不同（2 档 vs 12 档）。

## 口径的单一事实源与冷启

- 口径只写在 `policies/active_duty_clamp.txt`（一行 `floor` 或 `ceil`）。
- `scripts/gen_clamp_policy.sh` 把它生成成 `rtl/active_clamp.vh`
  （该头文件是生成物，已在 `.gitignore`），`duty_clamp.v` 与所有仿真/综合
  runner 都先跑这一步，因此冷启后仍是同一套规则。
- `scripts/flip_clamp_policy.sh` 翻转口径；翻面后过矮侧与过高侧两组样本的
  成品档位整体对调（2 ↔ 12）。

## 样本与验收

- 夹具 `tb/tb_pwm_clamp.v`：带内对照 + 四组越界样本
  （轻微偏矮 in=1、严重偏矮 in=0、轻微偏高 in=13、严重偏高 in=255），
  打印每样本的有效档位、单圈高拍数、越界侧与可交付标记。
- `harness/clamp_verify.py`：按当前口径核对 runner 产出的 `clamp.log`，
  贴边不统一、错贴对面边档、留白、标记熄灭均判负。
- `harness/clamp_flip.py`：两种口径各跑一遍，核对档位截然不同、组间对调、
  带内不受牵连，结束自动恢复验收前口径。
- 两份对外验收：
  1. 占空对照页（`/api/duty`）的高拍档位与周期刻度页（`/api/period`）的
     可交付标记读同一份口径与边档；终局并读（`/api/suite`）认准同一规则；
  2. 波形巡检与综合晒单保持亮绿（`duty_clamp` 为纯组合逻辑，无锁存）。
- 双路旁听（slot_a/slot_b）只走带内数据，双线程取样仍彼此分开，
  不参与越界裁决。

## 本地无 EDA 工具链时

`tools/ref_sim_clamp.py` 是周期精确的只读参考仿真器，用于本地核对；
正式验收仍以 `scripts/run_clamp.sh`（iverilog/yosys）为准。
