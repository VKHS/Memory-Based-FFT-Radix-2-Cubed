// One stage of the radix-2^3 pipeline: the radix-8 butterfly opened into three levels, each with its own delay.
//
// "digit" is the octal digit of the clock that belongs to this stage, as in r8_stage.v. There the butterfly works
// when the digit is 7. Here every level looks at one bit of it.
`timescale 1ns / 1ps

module r23_stage #(
    parameter WL    = 23,
    parameter D     = 8,
    parameter SHELF = 0                     // 0: delays as belts, 1: delays as shelves, see delay.v
) (
    input  wire            clk,
    input  wire            rst_n,
    input  wire            en,
    input  wire [2:0]      digit,
    input  wire [2*WL-1:0] in,
    output wire [2*WL-1:0] out
);
    localparam CW = 2 * WL;
    wire [CW-1:0] u, u_turned;              // interim result of level I, before and behind the rotation
    wire [CW-1:0] v, v_turned;              // interim result of level II

    // ----------------------------------------------------------------------------------------------------
    // [2] HOW THE WORDS OF A BUTTERFLY MEET
    //     flow graph    by the wiring    pairs 32, 16, 8 lines apart in stage 1 and 4, 2, 1 lines apart in stage 2
    //  => pipeline      by waiting       delays of 32, 16, 8 clocks in stage 1 and of 4, 2, 1 clocks in stage 2
    //     memory-based  by addresses     row j - b of bank j in stage 1, row b of bank j in stage 2
    //     radix 8       all eight        eight words at once; here they meet in pairs, three times
    // ----------------------------------------------------------------------------------------------------
    // ----------------------------------------------------------------------------------------------------
    // [1] WHERE AN INTERIM RESULT WAITS
    //     flow graph    on a wire        stage 2 takes C[a] in the same clock
    //  => pipeline      in a belt        place[i] <= place[i-1]: every word moves in every clock
    //     memory-based  at an address    word[wa] <= d: the word rests until it is recalled
    //     radix 8       as many places   there the pipeline has 7 belts of D, here 3 belts of 4 D, 2 D and D words
    // ----------------------------------------------------------------------------------------------------
    r2_level #(.WL(WL), .D(4*D), .SHELF(SHELF)) level_1 (
        .clk(clk), .rst_n(rst_n), .en(en), .work(digit[2]), .in(in), .out(u));

    // behind level I: -j. The word that leaves has waited 4 D clocks, its digit is (q1 p2 p3).
    wire [2:0] l1 = digit - 3'd4;
    rot8 #(.WL(WL)) minus_j (.z(u), .e({l1[2] & l1[1], 1'b0}), .y(u_turned));

    r2_level #(.WL(WL), .D(2*D), .SHELF(SHELF)) level_2 (
        .clk(clk), .rst_n(rst_n), .en(en), .work(digit[1]), .in(u_turned), .out(v));

    // behind level II: W8^(p3 (q1 + 2 q2)). The word that leaves has waited 6 D clocks, its digit is (q1 q2 p3).
    wire [2:0] l2 = digit - 3'd6;
    rot8 #(.WL(WL)) power_of_w8 (.z(v), .e(l2[0] ? {l2[1], l2[2]} : 2'd0), .y(v_turned));

    r2_level #(.WL(WL), .D(D), .SHELF(SHELF)) level_3 (
        .clk(clk), .rst_n(rst_n), .en(en), .work(digit[0]), .in(v_turned), .out(out));
endmodule
