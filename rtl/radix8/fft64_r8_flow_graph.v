// Radix-8 FFT, N = 64, as a flow graph: every butterfly and every twiddle factor of Figure 4 is a unit of its own.
//
// A whole transform per clock. Line a = 8 a1 + a0 takes the sample x[a] and gives the result X[a1 + 8 a0].
// The crucial parts [1] to [5] have the same numbers in every file, so the files can be read side by side.
`timescale 1ns / 1ps

module fft64_r8_flow_graph #(
    parameter DW   = 16,                    // word length of the samples
    parameter WL   = DW + 7,                // word length inside: 6 bits of growth and 1 for turned words
    parameter PIPE = 0                      // registers behind the twiddle multipliers
) (
    input  wire               clk,
    input  wire               rst_n,
    input  wire               in_valid,
    input  wire [64*2*DW-1:0] in,           // 64 samples {re, im}, line a at in[a*2*DW +: 2*DW]
    output wire               out_valid,
    output wire [64*2*WL-1:0] out           // 64 results in the order of the lines
);
    localparam CW = 2 * WL;                 // one complex word

    // ----------------------------------------------------------------------------------------------------
    // [1] WHERE AN INTERIM RESULT WAITS
    //  => flow graph    on a wire        stage 2 takes C[a] in the same clock
    //     pipeline      in a belt        place[i] <= place[i-1]: every word moves in every clock
    //     memory-based  at an address    word[wa] <= d: the word rests until it is recalled
    // ----------------------------------------------------------------------------------------------------
    wire [CW-1:0] x [0:63];                 // the 64 lines: samples
    wire [CW-1:0] A [0:63];                 // results of stage 1
    wire [CW-1:0] B [0:63];                 // the same behind the twiddle factors
    wire [CW-1:0] C [0:63];                 // the same behind PIPE registers
    wire [CW-1:0] y [0:63];                 // results of stage 2

    genvar a, b;
    generate
        // ----------------------------------------------------------------------------------------------------
        // [2] HOW THE EIGHT WORDS OF A BUTTERFLY MEET
        //  => flow graph    by the wiring    lines 8 m + b in stage 1, lines 8 b + m in stage 2
        //     pipeline      by waiting       seven delays of 8 clocks in stage 1, of 1 clock in stage 2
        //     memory-based  by addresses     row j - b of bank j in stage 1, row b of bank j in stage 2
        // ----------------------------------------------------------------------------------------------------
        // ----------------------------------------------------------------------------------------------------
        // [3] HOW MANY BUTTERFLIES THERE ARE
        //  => flow graph    16               one for every comb of the graph, all in the same clock
        //     pipeline      2                one per stage: it works when its octal digit of the clock is 7
        //     memory-based  1                one for all stages: it works in every clock
        // ----------------------------------------------------------------------------------------------------
        for (b = 0; b < 8; b = b + 1) begin : butterfly
            butterfly8 #(.WL(WL)) stage_1 (
                .x0(x[b]),    .x1(x[8+b]),  .x2(x[16+b]), .x3(x[24+b]),
                .x4(x[32+b]), .x5(x[40+b]), .x6(x[48+b]), .x7(x[56+b]),
                .y0(A[b]),    .y1(A[8+b]),  .y2(A[16+b]), .y3(A[24+b]),
                .y4(A[32+b]), .y5(A[40+b]), .y6(A[48+b]), .y7(A[56+b]));

            butterfly8 #(.WL(WL)) stage_2 (
                .x0(C[8*b]),   .x1(C[8*b+1]), .x2(C[8*b+2]), .x3(C[8*b+3]),
                .x4(C[8*b+4]), .x5(C[8*b+5]), .x6(C[8*b+6]), .x7(C[8*b+7]),
                .y0(y[8*b]),   .y1(y[8*b+1]), .y2(y[8*b+2]), .y3(y[8*b+3]),
                .y4(y[8*b+4]), .y5(y[8*b+5]), .y6(y[8*b+6]), .y7(y[8*b+7]));
        end

        // ----------------------------------------------------------------------------------------------------
        // [4] WHERE THE TWIDDLE FACTOR W64^(k0 n0) COMES FROM
        //  => flow graph    48 multipliers   every line has its own, the exponent is a constant
        //     pipeline      1 multiplier     the exponent comes from the clock
        //     memory-based  7 multipliers    the exponent is b k0 in stage 1 and 0 in stage 2
        // ----------------------------------------------------------------------------------------------------
        for (a = 0; a < 64; a = a + 1) begin : line
            localparam integer K0 = a / 8;
            localparam integer N0 = a % 8;
            localparam integer E  = K0 * N0;
            if (E == 0) begin : one
                assign B[a] = A[a];
            end else if (E == 16) begin : minus_j                // W64^16 = -j needs no multiplier
                rot8 #(.WL(WL)) rot (.z(A[a]), .e(2'd2), .y(B[a]));
            end else begin : turn
                twiddle64 #(.WL(WL)) rot (.z(A[a]), .e(E[5:0]), .y(B[a]));
            end

            // ----------------------------------------------------------------------------------------------------
            // [5] WHAT A REGISTER IN THE DATAPATH CHANGES (PIPE)
            //  => flow graph    nothing else     all lines get the same registers
            //     pipeline      the clock        the counter of stage 2 runs PIPE clocks behind
            //     memory-based  the schedule     stage 2 starts PIPE clocks later: it needs the last result of stage 1
            // ----------------------------------------------------------------------------------------------------
            delay #(.W(CW), .D(PIPE)) pipe (
                .clk(clk), .rst_n(rst_n), .en(1'b1), .in(B[a]), .out(C[a]));

            extend #(.DW(DW), .WL(WL)) sample (.in(in[a*2*DW +: 2*DW]), .out(x[a]));
            assign out[a*CW +: CW] = y[a];
        end
    endgenerate

    delay #(.W(1), .D(PIPE)) valid (
        .clk(clk), .rst_n(rst_n), .en(1'b1), .in(in_valid), .out(out_valid));
endmodule
