`ifndef PWM_PARAMS_VH
`define PWM_PARAMS_VH
`define PWM_CLK_DIV  4
`define PWM_PERIOD   16
`define PWM_DUTY     6
`define PWM_DEAD     2
// 占空参数合法带：高拍档位只许落在 [PWM_DUTY_MIN, PWM_DUTY_MAX]
`define PWM_DUTY_MIN 8'd2
`define PWM_DUTY_MAX 8'd12
`endif
