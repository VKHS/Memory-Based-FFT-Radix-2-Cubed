// Radix-2^3 FFT, N = 64, as a flow graph: every small butterfly and every rotation of Figure 17 is a unit of its own.
//
// A whole transform per clock. Line a takes the sample x[a] and gives the result X[k], k = a with its bits reversed.
// The crucial parts [1] to [5] have the same numbers in every file, so the files can be read side by side.
`timescale 1ns / 1ps

module fft64_r23_flow_graph #(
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
    //     radix 8       as many places   there the pipeline has 7 belts of D, here 3 belts of 4 D, 2 D and D words
    // ----------------------------------------------------------------------------------------------------
    wire [CW-1:0] x [0:63];                 // the 64 lines: samples
    wire [CW-1:0] A [0:63];                 // results of stage 1
    wire [CW-1:0] B [0:63];                 // the same behind the twiddle factors
    wire [CW-1:0] C [0:63];                 // the same behind PIPE registers
    wire [CW-1:0] y [0:63];                 // results of stage 2

    genvar a, b;
    generate
        // ----------------------------------------------------------------------------------------------------
        // [2] HOW THE WORDS OF A BUTTERFLY MEET
        //  => flow graph    by the wiring    pairs 32, 16, 8 lines apart in stage 1 and 4, 2, 1 lines apart in stage 2
        //     pipeline      by waiting       delays of 32, 16, 8 clocks in stage 1 and of 4, 2, 1 clocks in stage 2
        //     memory-based  by addresses     row j - b of bank j in stage 1, row b of bank j in stage 2
        //     radix 8       all eight        eight words at once; here they meet in pairs, three times
        // ----------------------------------------------------------------------------------------------------
        // ----------------------------------------------------------------------------------------------------
        // [3] HOW MANY BUTTERFLIES THERE ARE
        //  => flow graph    192 small ones   one addition and one subtraction each, all in the same clock
        //     pipeline      6 small ones     one per level: it works when its bit of the clock is 1
        //     memory-based  12 to 3          three levels for all stages, for 8 words down to 1 word per clock
        //     radix 8       16, 2 and 1      closed butterflies, each as large as 12 small ones
        // ----------------------------------------------------------------------------------------------------
        for (b = 0; b < 8; b = b + 1) begin : butterfly
            wire [8*CW-1:0] u1, v1, u2, v2;                     // new interim results between the levels
            level8 #(.WL(WL), .D(4)) level_1 (
                .x({x[56+b], x[48+b], x[40+b], x[32+b], x[24+b], x[16+b], x[8+b], x[b]}), .y(u1));
            level8 #(.WL(WL), .D(2)) level_2 (.x(u1), .y(v1));
            level8 #(.WL(WL), .D(1)) level_3 (
                .x(v1), .y({A[56+b], A[48+b], A[40+b], A[32+b], A[24+b], A[16+b], A[8+b], A[b]}));

            level8 #(.WL(WL), .D(4)) level_4 (
                .x({C[8*b+7], C[8*b+6], C[8*b+5], C[8*b+4], C[8*b+3], C[8*b+2], C[8*b+1], C[8*b]}), .y(u2));
            level8 #(.WL(WL), .D(2)) level_5 (.x(u2), .y(v2));
            level8 #(.WL(WL), .D(1)) level_6 (
                .x(v2), .y({y[8*b+7], y[8*b+6], y[8*b+5], y[8*b+4], y[8*b+3], y[8*b+2], y[8*b+1], y[8*b]}));
        end

        // ----------------------------------------------------------------------------------------------------
        // [4] WHERE THE TWIDDLE FACTOR W64^(k0 n0) COMES FROM
        //  => flow graph    48 multipliers   every line has its own, the exponent is a constant
        //     pipeline      1 multiplier     the exponent comes from the clock
        //     memory-based  7 to 1           the exponent is b k0 in stage 1 and 0 in stage 2
        //     radix 8       the same         only the order: here k0 is the line number with its bits reversed
        // ----------------------------------------------------------------------------------------------------
        for (a = 0; a < 64; a = a + 1) begin : line
            localparam integer K0 = 4*((a>>3)&1) + 2*((a>>4)&1) + ((a>>5)&1);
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
            //     radix 8       the same         opening the butterfly changes nothing here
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
