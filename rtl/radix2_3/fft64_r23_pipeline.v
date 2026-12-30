// Radix-2^3 FFT, N = 64, as a pipeline (R2^3SDF): one small butterfly per level, one word per clock.
// See Figure 18 and Film 9.
//
// The word of line a comes in at clock a and leaves 63 clocks later (PIPE = 0), in the order of the lines:
// X[0], X[32], X[16], ... A clock without a new sample (in_valid = 0) stops the pipeline.
// The crucial parts [1] to [5] have the same numbers in every file, so the files can be read side by side.
`timescale 1ns / 1ps

module fft64_r23_pipeline #(
    parameter DW    = 16,                   // word length of the samples
    parameter WL    = DW + 7,               // word length inside: 6 bits of growth and 1 for turned words
    parameter PIPE  = 0,                    // registers behind the twiddle multiplier
    parameter SHELF = 0                     // delays of stage 1: 0 shift registers, 1 small memories
) (
    input  wire            clk,
    input  wire            rst_n,
    input  wire            in_valid,
    input  wire [2*DW-1:0] in,              // {re, im}
    output wire            out_valid,
    output wire [2*WL-1:0] out
);
    localparam CW = 2 * WL;                 // one complex word
    wire [CW-1:0] x;                        // sample
    wire [CW-1:0] A;                        // result of stage 1
    wire [CW-1:0] B;                        // the same behind the twiddle factor
    wire [CW-1:0] C;                        // the same behind PIPE registers

    extend #(.DW(DW), .WL(WL)) sample (.in(in), .out(x));

    reg [5:0] t;                            // the clock modulo 64 is the whole control
    always @(posedge clk or negedge rst_n)
        if (!rst_n)        t <= 6'd0;
        else if (in_valid) t <= t + 6'd1;

    // ----------------------------------------------------------------------------------------------------
    // [3] HOW MANY BUTTERFLIES THERE ARE
    //     flow graph    192 small ones   one addition and one subtraction each, all in the same clock
    //  => pipeline      6 small ones     one per level: it works when its bit of the clock is 1
    //     memory-based  12 to 3          three levels for all stages, for 8 words down to 1 word per clock
    //     radix 8       16, 2 and 1      closed butterflies, each as large as 12 small ones
    // ----------------------------------------------------------------------------------------------------
    // The parts [1] and [2] are inside r23_stage.v.
    r23_stage #(.WL(WL), .D(8), .SHELF(SHELF)) stage_1 (
        .clk(clk), .rst_n(rst_n), .en(in_valid), .digit(t[5:3]), .in(x), .out(A));

    // ----------------------------------------------------------------------------------------------------
    // [4] WHERE THE TWIDDLE FACTOR W64^(k0 n0) COMES FROM
    //     flow graph    48 multipliers   every line has its own, the exponent is a constant
    //  => pipeline      1 multiplier     the exponent comes from the clock
    //     memory-based  7 to 1           the exponent is b k0 in stage 1 and 0 in stage 2
    //     radix 8       the same         only the order: here k0 is the line number with its bits reversed
    // ----------------------------------------------------------------------------------------------------
    wire [5:0] a  = t - 6'd56;              // line of the word that leaves stage 1: it has waited 56 clocks
    wire [2:0] k0 = {a[3], a[4], a[5]};
    wire [2:0] n0 = a[2:0];
    wire [5:0] e  = k0 * n0;
    twiddle64 #(.WL(WL)) rot (.z(A), .e(e), .y(B));

    // ----------------------------------------------------------------------------------------------------
    // [5] WHAT A REGISTER IN THE DATAPATH CHANGES (PIPE)
    //     flow graph    nothing else     all lines get the same registers
    //  => pipeline      the clock        the counter of stage 2 runs PIPE clocks behind
    //     memory-based  the schedule     stage 2 starts PIPE clocks later: it needs the last result of stage 1
    //     radix 8       the same         opening the butterfly changes nothing here
    // ----------------------------------------------------------------------------------------------------
    localparam [5:0] LATE = PIPE[5:0];
    wire       [5:0] t2   = t - LATE;
    delay #(.W(CW), .D(PIPE)) pipe (
        .clk(clk), .rst_n(rst_n), .en(in_valid), .in(B), .out(C));

    r23_stage #(.WL(WL), .D(1)) stage_2 (
        .clk(clk), .rst_n(rst_n), .en(in_valid), .digit(t2[2:0]), .in(C), .out(out));

    // the first result comes out together with sample 63 + PIPE
    localparam [6:0] FIRST = 7'd63 + PIPE[6:0];
    reg [6:0] seen;
    always @(posedge clk or negedge rst_n)
        if (!rst_n)                            seen <= 7'd0;
        else if (in_valid && (seen != FIRST))  seen <= seen + 7'd1;
    assign out_valid = in_valid && (seen == FIRST);
endmodule
