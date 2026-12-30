// Radix-8 FFT, N = 64, as a pipeline for eight words per clock (R8MDC): both butterflies work in every clock.
// See Figure 8 and Film 4.
//
// Lane m takes the samples of the lines 8 m + t at the clocks t = 0 to 7. The results of the lines 8 k0 + 0 to 8 k0 + 7
// leave together at clock 7 + k0 (PIPE = 0). A clock without new samples (in_valid = 0) stops the pipeline.
// The crucial parts [1] to [5] have the same numbers in every file, so the files can be read side by side.
`timescale 1ns / 1ps

module fft64_r8_pipeline_mdc #(
    parameter DW   = 16,                    // word length of the samples
    parameter WL   = DW + 7,                // word length inside: 6 bits of growth and 1 for turned words
    parameter PIPE = 0                      // registers behind the twiddle multipliers
) (
    input  wire              clk,
    input  wire              rst_n,
    input  wire              in_valid,
    input  wire [8*2*DW-1:0] in,            // lane m at in[m*2*DW +: 2*DW] = {re, im}
    output wire              out_valid,
    output wire [8*2*WL-1:0] out
);
    localparam CW = 2 * WL;                 // one complex word
    wire [CW-1:0] x [0:7];                  // samples
    wire [CW-1:0] A [0:7];                  // results of stage 1, lane k0
    wire [CW-1:0] B [0:7];                  // the same behind the twiddle factors
    wire [CW-1:0] C [0:7];                  // the same behind PIPE registers
    wire [CW-1:0] p [0:7];                  // in front of the switch, lane k0
    wire [CW-1:0] z [0:7];                  // the eight words for stage 2, lane n0
    wire [CW-1:0] y [0:7];                  // results of stage 2

    reg [2:0] t;                            // the clock modulo 8 is the whole control
    always @(posedge clk or negedge rst_n)
        if (!rst_n)        t <= 3'd0;
        else if (in_valid) t <= t + 3'd1;

    // ----------------------------------------------------------------------------------------------------
    // [3] HOW MANY BUTTERFLIES THERE ARE
    //     flow graph    16               one for every comb of the graph, all in the same clock
    //  => pipeline      2                one per stage: with eight words per clock both work in every clock
    //     memory-based  1                one for all stages: it works in every clock
    // ----------------------------------------------------------------------------------------------------
    butterfly8 #(.WL(WL)) stage_1 (
        .x0(x[0]), .x1(x[1]), .x2(x[2]), .x3(x[3]), .x4(x[4]), .x5(x[5]), .x6(x[6]), .x7(x[7]),
        .y0(A[0]), .y1(A[1]), .y2(A[2]), .y3(A[3]), .y4(A[4]), .y5(A[5]), .y6(A[6]), .y7(A[7]));

    butterfly8 #(.WL(WL)) stage_2 (
        .x0(z[0]), .x1(z[1]), .x2(z[2]), .x3(z[3]), .x4(z[4]), .x5(z[5]), .x6(z[6]), .x7(z[7]),
        .y0(y[0]), .y1(y[1]), .y2(y[2]), .y3(y[3]), .y4(y[4]), .y5(y[5]), .y6(y[6]), .y7(y[7]));

    // ----------------------------------------------------------------------------------------------------
    // [5] WHAT A REGISTER IN THE DATAPATH CHANGES (PIPE)
    //     flow graph    nothing else     all lines get the same registers
    //  => pipeline      the clock        the switch runs PIPE clocks behind
    //     memory-based  the schedule     stage 2 starts PIPE clocks later: it needs the last result of stage 1
    // ----------------------------------------------------------------------------------------------------
    localparam [2:0] LATE = PIPE[2:0];
    wire       [2:0] t2   = t - LATE;

    genvar m;
    generate
        for (m = 0; m < 8; m = m + 1) begin : lane
            extend #(.DW(DW), .WL(WL)) sample (.in(in[m*2*DW +: 2*DW]), .out(x[m]));

            // ----------------------------------------------------------------------------------------------------
            // [4] WHERE THE TWIDDLE FACTOR W64^(k0 n0) COMES FROM
            //     flow graph    48 multipliers   every line has its own, the exponent is a constant
            //  => pipeline      7 multipliers    one for each lane k0 > 0, n0 comes from the clock
            //     memory-based  7 multipliers    the exponent is b k0 in stage 1 and 0 in stage 2
            // ----------------------------------------------------------------------------------------------------
            wire [2:0] k0 = m[2:0];
            wire [5:0] e  = k0 * t;
            if (m == 0) begin : one
                assign B[m] = A[m];
            end else begin : turn
                twiddle64 #(.WL(WL)) rot (.z(A[m]), .e(e), .y(B[m]));
            end
            delay #(.W(CW), .D(PIPE)) pipe (
                .clk(clk), .rst_n(rst_n), .en(in_valid), .in(B[m]), .out(C[m]));

            // ----------------------------------------------------------------------------------------------------
            // [2] HOW THE EIGHT WORDS OF A BUTTERFLY MEET
            //     flow graph    by the wiring    lines 8 m + b in stage 1, lines 8 b + m in stage 2
            //  => pipeline      by a switch      lane m takes the word of lane t - m, another lane in every clock
            //     memory-based  by addresses     row j - b of bank j in stage 1, row b of bank j in stage 2
            // ----------------------------------------------------------------------------------------------------
            wire [2:0] from = t2 - m[2:0];

            // ----------------------------------------------------------------------------------------------------
            // [1] WHERE AN INTERIM RESULT WAITS
            //     flow graph    on a wire        stage 2 takes C[a] in the same clock
            //  => pipeline      in two belts     lane k0 waits k0 clocks, lane n0 waits 7 - n0 clocks
            //     memory-based  at an address    word[wa] <= d: the word rests until it is recalled
            // ----------------------------------------------------------------------------------------------------
            delay #(.W(CW), .D(m)) front (
                .clk(clk), .rst_n(rst_n), .en(in_valid), .in(C[m]), .out(p[m]));
            delay #(.W(CW), .D(7 - m)) behind (
                .clk(clk), .rst_n(rst_n), .en(in_valid), .in(p[from]), .out(z[m]));

            assign out[m*CW +: CW] = y[m];
        end
    endgenerate

    // the first results come out together with the samples of clock 7 + PIPE
    localparam [6:0] FIRST = 7'd7 + PIPE[6:0];
    reg [6:0] seen;
    always @(posedge clk or negedge rst_n)
        if (!rst_n)                            seen <= 7'd0;
        else if (in_valid && (seen != FIRST))  seen <= seen + 7'd1;
    assign out_valid = in_valid && (seen == FIRST);
endmodule
