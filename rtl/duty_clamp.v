// 占空越界贴边钩：
// 占空参数在合法带内时原样放行；越出合法带时按统一贴边口径裁决，
// 永远交出合法下限档或合法上限档之一，不允许整圈留白拒付。
// 口径由 rtl/active_clamp.vh 给定（DUTY_CLAMP_FLOOR / DUTY_CLAMP_CEIL），
// 缺省回到贴下限，保证冷启后仍有同一套确定规则。
`include "pwm_params.vh"
module duty_clamp (
    input  wire [7:0] duty_in,
    output wire [7:0] duty_eff,
    output wire       out_of_band,
    output wire       low_side,
    output wire       high_side,
    output wire       deliverable
);
    wire below = duty_in < `PWM_DUTY_MIN;
    wire above = duty_in > `PWM_DUTY_MAX;

    assign out_of_band = below | above;
    assign low_side    = below;
    assign high_side   = above;

`ifdef DUTY_CLAMP_CEIL
    // 贴上限可交：越界后的高拍集合必须等于合法上限档
    assign duty_eff = out_of_band ? `PWM_DUTY_MAX : duty_in;
`else
    // 贴下限可交（缺省口径）：越界后的高拍集合必须等于合法下限档
    assign duty_eff = out_of_band ? `PWM_DUTY_MIN : duty_in;
`endif

    // 带内照常可交；越界后贴到合法档，成品依旧可交，绝不交空圈
    assign deliverable = 1'b1;
endmodule
