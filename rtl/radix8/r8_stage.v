// One stage of the radix-8 pipeline: one butterfly and seven delays of D words.
//
// "digit" is the octal digit of the clock that belongs to this stage. While it runs from 0 to 6 the delays fill
// and the results of the last round leave them. When it is 7 the butterfly works: seven words come out of the
// delays, the eighth is just coming in, and seven results take the places that become free.
`timescale 1ns / 1ps

module r8_stage #(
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
    wire          work = (digit == 3'd7);
    wire [CW-1:0] old [1:8];                // the word that leaves delay j; old[8] is the word that comes in
    wire [CW-1:0] y   [0:7];
    assign old[8] = in;

    // ----------------------------------------------------------------------------------------------------
    // [2] HOW THE EIGHT WORDS OF A BUTTERFLY MEET
    //     flow graph    by the wiring    lines 8 m + b in stage 1, lines 8 b + m in stage 2
    //  => pipeline      by waiting       seven delays of 8 clocks in stage 1, of 1 clock in stage 2
    //     memory-based  by addresses     row j - b of bank j in stage 1, row b of bank j in stage 2
    // ----------------------------------------------------------------------------------------------------
    butterfly8 #(.WL(WL)) bf (
        .x0(old[1]), .x1(old[2]), .x2(old[3]), .x3(old[4]),
        .x4(old[5]), .x5(old[6]), .x6(old[7]), .x7(in),
        .y0(y[0]),   .y1(y[1]),   .y2(y[2]),   .y3(y[3]),
        .y4(y[4]),   .y5(y[5]),   .y6(y[6]),   .y7(y[7]));

    // ----------------------------------------------------------------------------------------------------
    // [1] WHERE AN INTERIM RESULT WAITS
    //     flow graph    on a wire        stage 2 takes C[a] in the same clock
    //  => pipeline      in a belt        place[i] <= place[i-1]: every word moves in every clock
    //     memory-based  at an address    word[wa] <= d: the word rests until it is recalled
    // ----------------------------------------------------------------------------------------------------
    genvar j;
    generate
        for (j = 1; j <= 7; j = j + 1) begin : gate
            delay #(.W(CW), .D(D), .SHELF(SHELF)) hold (
                .clk(clk), .rst_n(rst_n), .en(en),
                .in(work ? y[j] : old[j+1]),
                .out(old[j]));
        end
    endgenerate
    assign out = work ? y[0] : old[1];
endmodule
