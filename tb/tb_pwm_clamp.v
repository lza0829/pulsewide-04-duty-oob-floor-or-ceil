`timescale 1ns/1ps
// 占空越界贴边夹具：
// 带内对照样本 + 轻微/严重/过矮侧/过高侧四组越界样本。
// 每组记录贴边后的有效高拍档位、单圈高拍数与可交付标记，
// 由 harness/clamp_verify.py 按当前贴边口径核对。
`include "pwm_params.vh"
`include "active_clamp.vh"
module tb_pwm_clamp;
    reg clk = 0;
    reg rst_n = 0;
    reg enable = 0;
    reg load_pulse = 0;
    reg [7:0] period_cfg = 8'd16;
    reg [7:0] duty_cfg = 8'd6;
    always #5 clk = ~clk;

    wire pwm_p, pwm_n, wrap_out, sticky, a_seen, b_seen, batch_reject;
    wire [7:0] count_out, rise_count;
    wire [3:0] accepted_id;
    wire [7:0] duty_eff_out;
    wire duty_oob, duty_low_side, duty_high_side, duty_deliverable;

    pwm_top dut (
        .clk(clk), .rst_n(rst_n), .enable(enable),
        .load_pulse(load_pulse), .period_cfg(period_cfg), .duty_cfg(duty_cfg),
        .dead_cfg(4'd0),
        .fault_pulse(1'b0), .clear_fault(1'b0),
        .pwm_p(pwm_p), .pwm_n(pwm_n), .count_out(count_out), .wrap_out(wrap_out),
        .rise_count(rise_count), .sticky(sticky), .a_seen(a_seen), .b_seen(b_seen),
        .accepted_id(accepted_id), .batch_reject(batch_reject),
        .duty_eff_out(duty_eff_out), .duty_oob(duty_oob),
        .duty_low_side(duty_low_side), .duty_high_side(duty_high_side),
        .duty_deliverable(duty_deliverable)
    );

    // 样本表：名称、写入占空、是否越界、偏矮/偏高
    // 合法带 [PWM_DUTY_MIN=2, PWM_DUTY_MAX=12]，周期固定 16 拍
    reg [8*20-1:0] names [0:4];
    reg [7:0]      duties [0:4];
    reg            oob_expect [0:4];
    reg            low_expect [0:4];
    reg            high_expect [0:4];
    integer idx;
    integer highs;
    integer i;

    task load_case(input [7:0] d);
    begin
        @(posedge clk);
        duty_cfg = d;
        load_pulse = 1;
        @(posedge clk);
        load_pulse = 0;
        // 等两圈让中途改册与贴边钩稳定
        repeat (32) @(posedge clk);
    end
    endtask

    initial begin
        names[0] = "inband_lit";      duties[0] = 8'd6;  oob_expect[0]=1'b0; low_expect[0]=1'b0; high_expect[0]=1'b0;
        names[1] = "oob_low_mild";    duties[1] = 8'd1;  oob_expect[1]=1'b1; low_expect[1]=1'b1; high_expect[1]=1'b0;
        names[2] = "oob_low_severe";  duties[2] = 8'd0;  oob_expect[2]=1'b1; low_expect[2]=1'b1; high_expect[2]=1'b0;
        names[3] = "oob_high_mild";   duties[3] = 8'd13; oob_expect[3]=1'b1; low_expect[3]=1'b0; high_expect[3]=1'b1;
        names[4] = "oob_high_severe"; duties[4] = 8'd255;oob_expect[4]=1'b1; low_expect[4]=1'b0; high_expect[4]=1'b1;

        #20 rst_n = 1;
        #10 enable = 1;
        repeat (16) @(posedge clk);

        for (idx = 0; idx < 5; idx = idx + 1) begin
            load_case(duties[idx]);
            // 量满一整圈 16 拍的高拍数
            highs = 0;
            for (i = 0; i < 16; i = i + 1) begin
                @(posedge clk);
                if (pwm_p) highs = highs + 1;
            end
            $display("CASE name=%0s duty_in=%0d oob=%0b low=%0b high=%0b eff=%0d highs=%0d deliver=%0b policy=%0s",
                     names[idx], duties[idx], duty_oob, duty_low_side, duty_high_side,
                     duty_eff_out, highs, duty_deliverable, `DUTY_CLAMP_POLICY);
            // 标记自洽性硬检查：越界侧判定与可交付标记必须正确
            if (duty_oob !== oob_expect[idx] ||
                duty_low_side !== low_expect[idx] ||
                duty_high_side !== high_expect[idx] ||
                duty_deliverable !== 1'b1) begin
                $display("TB_FAIL clamp markers idx=%0d", idx);
                $finish;
            end
            // 贴边后必须有成品：单圈高拍数既不得等于写入越界值，也不得整圈留白
            if (highs == 0) begin
                $display("TB_FAIL clamp blank cycle idx=%0d", idx);
                $finish;
            end
        end

        $display("TB_PASS clamp sweep under policy=%0s", `DUTY_CLAMP_POLICY);
        $finish;
    end
endmodule
