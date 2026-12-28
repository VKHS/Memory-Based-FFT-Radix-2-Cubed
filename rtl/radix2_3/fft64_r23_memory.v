// Radix-2^3 FFT, N = 64, as a memory-based processor for eight words per clock: the open butterfly between the same
// eight banks. See Figure 21 and Film 10.
//
// load     64 clocks with in_valid = 1: sample n goes to address n. In the same clock the result of the last transform
//          leaves this address, so the results come out in the order of the lines: X[0], X[32], X[16], ...
// run      2 stages of 8 butterflies, one butterfly per clock: 16 clocks (PIPE = 0). in_ready is 0 during this time.
//
// Address a = 8 a1 + a0 lies in bank (a1 + a0) mod 8, row a1.
// The crucial parts [1] to [5] have the same numbers in every file, so the files can be read side by side.
`timescale 1ns / 1ps

module fft64_r23_memory #(
    parameter DW   = 16,                    // word length of the samples
    parameter WL   = DW + 7,                // word length inside: 6 bits of growth and 1 for turned words
    parameter PIPE = 0                      // registers behind the twiddle multipliers, 0 to 8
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
    wire [CW-1:0] q [0:7];                  // the word that bank j gives out
    wire [CW-1:0] x [0:7];                  // the eight legs of the butterfly
    wire [CW-1:0] A [0:7];                  // its results
    wire [CW-1:0] B [0:7];                  // the same behind the twiddle factors
    wire [CW-1:0] C [0:7];                  // the same behind PIPE registers

    extend #(.DW(DW), .WL(WL)) sample (.in(in), .out(first));

    // ----------------------------------------------------------------------------------------------------
    // [5] WHAT A REGISTER IN THE DATAPATH CHANGES (PIPE)
    //     flow graph    nothing else     all lines get the same registers
    //     pipeline      the clock        the counter of stage 2 runs PIPE clocks behind
    //  => memory-based  the schedule     stage 2 starts PIPE clocks later: it needs the last result of stage 1
    //     radix 8       the same         opening the butterfly changes nothing here
    // ----------------------------------------------------------------------------------------------------
    localparam [3:0] LAST = 4'd7 + PIPE[3:0];   // last clock of a stage: now all its results are stored
    reg        run, stage, full;            // full: the memory holds results
    reg  [5:0] n;                           // address while loading
    reg  [3:0] c;                           // clock within the stage
    wire       go = run && !c[3];           // a butterfly is recalled in this clock
    wire [2:0] b  = c[2:0];                 // its number
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin
            run <= 1'b0;  stage <= 1'b0;  full <= 1'b0;  n <= 6'd0;  c <= 4'd0;
        end else if (!run) begin
            if (in_valid) n <= n + 6'd1;
            if (in_valid && (n == 6'd63)) run <= 1'b1;
        end else if (c != LAST) begin
            c <= c + 4'd1;
        end else begin
            c     <= 4'd0;
            stage <= !stage;
            if (stage) begin run <= 1'b0;  full <= 1'b1; end
        end

    // the butterfly whose results are stored in this clock: the same numbers PIPE clocks later
    wire       go_w, stage_w;
    wire [2:0] b_w;
    delay #(.W(5), .D(PIPE)) late (
        .clk(clk), .rst_n(rst_n), .en(1'b1), .in({go, stage, b}), .out({go_w, stage_w, b_w}));

    genvar j, m;
    generate
        for (j = 0; j < 8; j = j + 1) begin : memory
            // ----------------------------------------------------------------------------------------------------
            // [2] HOW THE WORDS OF A BUTTERFLY MEET
            //     flow graph    by the wiring    pairs 32, 16, 8 lines apart in stage 1 and 4, 2, 1 lines apart in stage 2
            //     pipeline      by waiting       delays of 32, 16, 8 clocks in stage 1 and of 4, 2, 1 clocks in stage 2
            //  => memory-based  by addresses     row j - b of bank j in stage 1, row b of bank j in stage 2
            //     radix 8       all eight        eight words at once; here they meet in pairs, three times
            // ----------------------------------------------------------------------------------------------------
            wire [2:0] leg   = j[2:0] - b;                      // the leg whose word lies in bank j
            wire [2:0] row   = !run ? n[5:3] : stage ? b : leg;
            wire [2:0] leg_w = j[2:0] - b_w;                    // and the leg that goes back to bank j
            wire [2:0] row_w = !run ? n[5:3] : stage_w ? b_w : leg_w;

            // ----------------------------------------------------------------------------------------------------
            // [1] WHERE AN INTERIM RESULT WAITS
            //     flow graph    on a wire        stage 2 takes C[a] in the same clock
            //     pipeline      in a belt        place[i] <= place[i-1]: every word moves in every clock
            //  => memory-based  at an address    word[wa] <= d: the word rests until it is recalled
            //     radix 8       as many places   there the pipeline has 7 belts of D, here 3 belts of 4 D, 2 D and D words
            // ----------------------------------------------------------------------------------------------------
            wire [2:0] digits = n[5:3] + n[2:0];                // bank of address n
            bank #(.W(CW), .ROWS(8)) ram (
                .clk(clk),
                .ra(row),   .q(q[j]),
                .wa(row_w), .d(run ? C[leg_w] : first),
                .we(run ? go_w : in_valid && (digits == j[2:0])));
        end

        for (m = 0; m < 8; m = m + 1) begin : line
            wire [2:0] from = m[2:0] + b;                       // read rotator: leg m comes from bank m + b
            assign x[m] = q[from];

            // ----------------------------------------------------------------------------------------------------
            // [4] WHERE THE TWIDDLE FACTOR W64^(k0 n0) COMES FROM
            //     flow graph    48 multipliers   every line has its own, the exponent is a constant
            //     pipeline      1 multiplier     the exponent comes from the clock
            //  => memory-based  7 to 1           the exponent is b k0 in stage 1 and 0 in stage 2
            //     radix 8       the same         only the order: here k0 is the line number with its bits reversed
            // ----------------------------------------------------------------------------------------------------
            wire [2:0] k0 = {m[0], m[1], m[2]};
            wire [5:0] e  = stage ? 6'd0 : b * k0;
            if (m == 0) begin : one
                assign B[m] = A[m];
            end else begin : turn
                twiddle64 #(.WL(WL)) rot (.z(A[m]), .e(e), .y(B[m]));
            end
            delay #(.W(CW), .D(PIPE)) pipe (
                .clk(clk), .rst_n(rst_n), .en(1'b1), .in(B[m]), .out(C[m]));
        end
    endgenerate

    // ----------------------------------------------------------------------------------------------------
    // [3] HOW MANY BUTTERFLIES THERE ARE
    //     flow graph    192 small ones   one addition and one subtraction each, all in the same clock
    //     pipeline      6 small ones     one per level: it works when its bit of the clock is 1
    //  => memory-based  12 to 3          three levels for all stages, for 8 words down to 1 word per clock
    //     radix 8       16, 2 and 1      closed butterflies, each as large as 12 small ones
    // ----------------------------------------------------------------------------------------------------
    wire [8*CW-1:0] u, v;                   // new interim results between the levels
    level8 #(.WL(WL), .D(4)) level_1 (.x({x[7], x[6], x[5], x[4], x[3], x[2], x[1], x[0]}), .y(u));
    level8 #(.WL(WL), .D(2)) level_2 (.x(u), .y(v));
    level8 #(.WL(WL), .D(1)) level_3 (.x(v), .y({A[7], A[6], A[5], A[4], A[3], A[2], A[1], A[0]}));

    // unload: the result at address n leaves while sample n comes in
    wire [2:0] here = n[5:3] + n[2:0];
    assign in_ready  = !run;
    assign out_valid = !run && in_valid && full;
    assign out       = q[here];
endmodule
