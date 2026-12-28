// Radix-2^3 FFT, N = 64, as a memory-based processor for one word per clock: one memory of 64 words and one stage of
// the pipeline with short delays of 4, 2 and 1 words. See Figure 22 (P = 1) and Film 11.
//
// load     64 clocks with in_valid = 1: sample n goes to address n. In the same clock the result of the last transform
//          leaves this address, so the results come out in the order of the lines: X[0], X[32], X[16], ...
// run      2 stages of 64 words, one word per clock, and 7 clocks until the last word is back: 135 clocks (PIPE = 0).
//          in_ready is 0 during this time.
//
// The crucial parts [1] to [5] have the same numbers in every file, so the files can be read side by side.
`timescale 1ns / 1ps

module fft64_r23_memory_1 #(
    parameter DW   = 16,                    // word length of the samples
    parameter WL   = DW + 7,                // word length inside: 6 bits of growth and 1 for turned words
    parameter PIPE = 0                      // registers behind the twiddle multiplier, 0 to 7
) (
    input  wire            clk,
    input  wire            rst_n,
    input  wire            in_valid,
    output wire            in_ready,
    input  wire [2*DW-1:0] in,              // {re, im}
    output wire            out_valid,
    output wire [2*WL-1:0] out
);
    localparam CW = 2 * WL;                 // one complex word
    wire [CW-1:0] first;                    // the sample that comes in
    wire [CW-1:0] x;                        // the word that is recalled
    wire [CW-1:0] A;                        // the result that leaves the small pipeline
    wire [CW-1:0] B;                        // the same behind the twiddle factor
    wire [CW-1:0] C;                        // the same behind PIPE registers

    extend #(.DW(DW), .WL(WL)) sample (.in(in), .out(first));

    // ----------------------------------------------------------------------------------------------------
    // [5] WHAT A REGISTER IN THE DATAPATH CHANGES (PIPE)
    //     flow graph    nothing else     all lines get the same registers
    //     pipeline      the clock        the counter of stage 2 runs PIPE clocks behind
    //  => memory-based  the schedule     here the shortest wait is 8 clocks: up to PIPE = 7 only the end moves
    //     radix 8       the same         opening the butterfly changes nothing here
    // ----------------------------------------------------------------------------------------------------
    localparam [7:0] LATE = 8'd7 + PIPE[7:0];   // clocks from recalling a word to storing it
    localparam [7:0] LAST = 8'd127 + LATE;
    reg        run, full;                   // full: the memory holds results
    reg  [5:0] n;                           // address while loading
    reg  [7:0] c;                           // clock of the transform
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin
            run <= 1'b0;  full <= 1'b0;  n <= 6'd0;  c <= 8'd0;
        end else if (!run) begin
            if (in_valid) n <= n + 6'd1;
            if (in_valid && (n == 6'd63)) run <= 1'b1;
        end else if (c != LAST) begin
            c <= c + 8'd1;
        end else begin
            c <= 8'd0;  run <= 1'b0;  full <= 1'b1;
        end

    // ----------------------------------------------------------------------------------------------------
    // [2] HOW THE WORDS OF A BUTTERFLY MEET
    //     flow graph    by the wiring    pairs 32, 16, 8 lines apart in stage 1 and 4, 2, 1 lines apart in stage 2
    //     pipeline      by waiting       delays of 32, 16, 8 clocks in stage 1 and of 4, 2, 1 clocks in stage 2
    //  => memory-based  by both          addresses recall the eight words of butterfly b, delays of 4, 2, 1 join the pairs
    //     radix 8       all eight        eight words at once; here they meet in pairs, three times
    // ----------------------------------------------------------------------------------------------------
    wire       stage  = c[6];
    wire [2:0] b      = c[5:3];             // number of the butterfly
    wire [2:0] m      = c[2:0];             // its word
    wire [5:0] recall = stage ? {b, m} : {m, b};

    wire [7:0] w      = c - LATE;           // the word that is stored now was recalled LATE clocks ago
    wire [5:0] store  = w[6] ? {w[5:3], w[2:0]} : {w[2:0], w[5:3]};

    // ----------------------------------------------------------------------------------------------------
    // [1] WHERE AN INTERIM RESULT WAITS
    //     flow graph    on a wire        stage 2 takes C[a] in the same clock
    //     pipeline      in a belt        place[i] <= place[i-1]: every word moves in every clock
    //  => memory-based  at an address    between the stages; between the levels in the 7 registers of the short delays
    //     radix 8       as many places   there the pipeline has 7 belts of D, here 3 belts of 4 D, 2 D and D words
    // ----------------------------------------------------------------------------------------------------
    bank #(.W(CW), .ROWS(64)) ram (
        .clk(clk),
        .ra(run ? recall : n), .q(x),
        .wa(run ? store : n),  .d(run ? C : first),
        .we(run ? (c >= LATE) : in_valid));

    // ----------------------------------------------------------------------------------------------------
    // [3] HOW MANY BUTTERFLIES THERE ARE
    //     flow graph    192 small ones   one addition and one subtraction each, all in the same clock
    //     pipeline      6 small ones     one per level: it works when its bit of the clock is 1
    //  => memory-based  12 to 3          here 3: stage 2 of the pipeline, used for all stages
    //     radix 8       16, 2 and 1      closed butterflies, each as large as 12 small ones
    // ----------------------------------------------------------------------------------------------------
    r23_stage #(.WL(WL), .D(1)) the_only_one (
        .clk(clk), .rst_n(rst_n), .en(run), .digit(c[2:0]), .in(x), .out(A));

    // ----------------------------------------------------------------------------------------------------
    // [4] WHERE THE TWIDDLE FACTOR W64^(k0 n0) COMES FROM
    //     flow graph    48 multipliers   every line has its own, the exponent is a constant
    //     pipeline      1 multiplier     the exponent comes from the clock
    //  => memory-based  7 to 1           here 1: the exponent is b k0 in stage 1 and 0 in stage 2
    //     radix 8       the same         only the order: here k0 is the line number with its bits reversed
    // ----------------------------------------------------------------------------------------------------
    wire [7:0] l  = c - 8'd7;               // the word that leaves the small pipeline has waited 4 + 2 + 1 clocks
    wire [2:0] k0 = {l[0], l[1], l[2]};
    wire [5:0] e  = l[6] ? 6'd0 : l[5:3] * k0;
    twiddle64 #(.WL(WL)) rot (.z(A), .e(e), .y(B));
    delay #(.W(CW), .D(PIPE)) pipe (
        .clk(clk), .rst_n(rst_n), .en(run), .in(B), .out(C));

    // unload: the result at address n leaves while sample n comes in
    assign in_ready  = !run;
    assign out_valid = !run && in_valid && full;
    assign out       = x;
endmodule
