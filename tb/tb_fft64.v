// Feeds the same eight transforms into all eight machines and compares every result bit by bit with tb/results.hex.
//
//   samples.hex    8 x 64 samples  {re, im}, 16 bits each
//   results.hex    8 x 64 results  {re, im}, 23 bits each, in the order of the lines of the radix-8 graph
//
// The radix-2^3 machines must give the same bits in the order of their own lines. With GAPS = 1 the samples come
// with random pauses. Both files are written by   python -m models.fixed_point
`timescale 1ns / 1ps

module tb_fft64;
    parameter PIPE  = 0;                    // registers behind the twiddle multipliers
    parameter SHELF = 0;                    // delays of the pipelines as shift registers (0) or as memories (1)
    parameter GAPS  = 0;
    localparam DW = 16, WL = 23, T = 8;

    reg clk = 1'b0, rst_n = 1'b0;
    always #5 clk = !clk;
    initial begin
        repeat (4) @(posedge clk);
        #1 rst_n = 1'b1;
    end

    // ---- machines with one word per clock -----------------------------------------------------------
    wire [4:0] v, r, ov;                    // sample valid, machine ready, result valid
    wire [2*DW-1:0] s [0:4];
    wire [2*WL-1:0] o [0:4];
    wire [7:0] done;
    wire [7:0] good;
    assign r[1:0] = 2'b11;

    fft64_r8_pipeline   #(.DW(DW), .WL(WL), .PIPE(PIPE), .SHELF(SHELF)) r8_pipeline  (.clk(clk), .rst_n(rst_n), .in_valid(v[0]), .in(s[0]), .out_valid(ov[0]), .out(o[0]));
    fft64_r23_pipeline  #(.DW(DW), .WL(WL), .PIPE(PIPE), .SHELF(SHELF)) r23_pipeline (.clk(clk), .rst_n(rst_n), .in_valid(v[1]), .in(s[1]), .out_valid(ov[1]), .out(o[1]));
    fft64_r8_memory     #(.DW(DW), .WL(WL), .PIPE(PIPE)) r8_memory    (.clk(clk), .rst_n(rst_n), .in_valid(v[2]), .in_ready(r[2]), .in(s[2]), .out_valid(ov[2]), .out(o[2]));
    fft64_r23_memory    #(.DW(DW), .WL(WL), .PIPE(PIPE)) r23_memory   (.clk(clk), .rst_n(rst_n), .in_valid(v[3]), .in_ready(r[3]), .in(s[3]), .out_valid(ov[3]), .out(o[3]));
    fft64_r23_memory_1  #(.DW(DW), .WL(WL), .PIPE(PIPE)) r23_memory_1 (.clk(clk), .rst_n(rst_n), .in_valid(v[4]), .in_ready(r[4]), .in(s[4]), .out_valid(ov[4]), .out(o[4]));

    // ---- machines with 8 and 64 words per clock -----------------------------------------------------
    wire v8, ov8, v64a, v64b, ov64a, ov64b;
    wire [8*2*DW-1:0]  s8;
    wire [8*2*WL-1:0]  o8;
    wire [64*2*DW-1:0] s64a, s64b;
    wire [64*2*WL-1:0] o64a, o64b;
    fft64_r8_pipeline_mdc #(.DW(DW), .WL(WL), .PIPE(PIPE)) r8_mdc (.clk(clk), .rst_n(rst_n), .in_valid(v8), .in(s8), .out_valid(ov8), .out(o8));
    fft64_r8_flow_graph   #(.DW(DW), .WL(WL), .PIPE(PIPE)) r8_flow  (.clk(clk), .rst_n(rst_n), .in_valid(v64a), .in(s64a), .out_valid(ov64a), .out(o64a));
    fft64_r23_flow_graph  #(.DW(DW), .WL(WL), .PIPE(PIPE)) r23_flow (.clk(clk), .rst_n(rst_n), .in_valid(v64b), .in(s64b), .out_valid(ov64b), .out(o64b));

    // ---- one checker for each machine, RADIX = 2 for the line order of radix 2^3 ----------------------
    checker64 #(.NAME("radix 8    flow graph       "), .P(64), .RADIX(8), .GAPS(GAPS)) c0 (clk, rst_n, v64a, 1'b1, s64a, ov64a, o64a, done[0], good[0]);
    checker64 #(.NAME("radix 8    pipeline R8SDF   "), .P(1),  .RADIX(8), .GAPS(GAPS)) c1 (clk, rst_n, v[0], r[0], s[0], ov[0], o[0], done[1], good[1]);
    checker64 #(.NAME("radix 8    pipeline R8MDC   "), .P(8),  .RADIX(8), .GAPS(GAPS)) c2 (clk, rst_n, v8, 1'b1, s8, ov8, o8, done[2], good[2]);
    checker64 #(.NAME("radix 8    memory, 8 words  "), .P(1),  .RADIX(8), .GAPS(GAPS)) c3 (clk, rst_n, v[2], r[2], s[2], ov[2], o[2], done[3], good[3]);
    checker64 #(.NAME("radix 2^3  flow graph       "), .P(64), .RADIX(2), .GAPS(GAPS)) c4 (clk, rst_n, v64b, 1'b1, s64b, ov64b, o64b, done[4], good[4]);
    checker64 #(.NAME("radix 2^3  pipeline R2^3SDF "), .P(1),  .RADIX(2), .GAPS(GAPS)) c5 (clk, rst_n, v[1], r[1], s[1], ov[1], o[1], done[5], good[5]);
    checker64 #(.NAME("radix 2^3  memory, 8 words  "), .P(1),  .RADIX(2), .GAPS(GAPS)) c6 (clk, rst_n, v[3], r[3], s[3], ov[3], o[3], done[6], good[6]);
    checker64 #(.NAME("radix 2^3  memory, 1 word   "), .P(1),  .RADIX(2), .GAPS(GAPS)) c7 (clk, rst_n, v[4], r[4], s[4], ov[4], o[4], done[7], good[7]);

`ifdef WAVE
    // make wave: the radix-8 machines and all signals that hold word 19, see Figure 28 of the README.
    // A word of a net array has no name of its own in the waveform file, so it gets one here.
    wire [2*WL-1:0] flow_x19 = r8_flow.x[19], flow_A19 = r8_flow.A[19], flow_B19 = r8_flow.B[19];
    wire [2*WL-1:0] flow_C19 = r8_flow.C[19], flow_y19 = r8_flow.y[19];
    wire [2*WL-1:0] pipe_y2 = r8_pipeline.stage_1.y[2], pipe_y3 = r8_pipeline.stage_2.y[3];
    wire [2*WL-1:0] memory_x2 = r8_memory.x[2], memory_C2 = r8_memory.C[2];
    wire [2*WL-1:0] memory_x3 = r8_memory.x[3], memory_C3 = r8_memory.C[3];
    integer w;
    initial begin
        $dumpfile("build/fft64.vcd");
        $dumpvars(1, r8_flow, r8_pipeline, r8_pipeline.stage_1, r8_pipeline.stage_2, r8_memory, r8_memory.memory[5].ram);
        $dumpvars(0, flow_x19, flow_A19, flow_B19, flow_C19, flow_y19, pipe_y2, pipe_y3);
        $dumpvars(0, memory_x2, memory_C2, memory_x3, memory_C3);
        for (w = 0; w < 8; w = w + 1) begin
            $dumpvars(0, r8_pipeline.stage_1.gate[2].hold.belt.place[w], r8_pipeline.stage_1.gate[1].hold.belt.place[w]);
            $dumpvars(0, r8_memory.memory[5].ram.word[w]);
        end
        $dumpvars(0, r8_pipeline.stage_2.gate[7].hold.belt.place[0], r8_pipeline.stage_2.gate[6].hold.belt.place[0]);
        $dumpvars(0, r8_pipeline.stage_2.gate[5].hold.belt.place[0], r8_pipeline.stage_2.gate[4].hold.belt.place[0]);
        $dumpvars(0, r8_pipeline.stage_2.gate[3].hold.belt.place[0], r8_pipeline.stage_2.gate[2].hold.belt.place[0]);
        $dumpvars(0, r8_pipeline.stage_2.gate[1].hold.belt.place[0]);
    end
`endif

    initial begin
        $display("PIPE = %0d, SHELF = %0d, GAPS = %0d", PIPE, SHELF, GAPS);
        wait (&done);
        @(posedge clk);
        if (&good) $display("ALL MACHINES GIVE THE SAME BITS");
        else       $display("ERRORS FOUND");
        $finish;
    end
    initial begin
        #400000 $display("TIME IS OVER, done = %b", done);
        $finish;
    end
endmodule


// Sends T transforms with P words per clock and checks the results. Lane m carries the lines m*64/P + t at clock t of the
// input. At the output the lanes carry P neighbouring lines.
module checker64 #(
    parameter NAME  = "",
    parameter P     = 1,
    parameter RADIX = 8,
    parameter GAPS  = 0,
    parameter DW    = 16,
    parameter WL    = 23,
    parameter T     = 8
) (
    input  wire              clk,
    input  wire              rst_n,
    output reg               v,
    input  wire              ready,
    output reg  [P*2*DW-1:0] s,
    input  wire              ov,
    input  wire [P*2*WL-1:0] o,
    output reg               done,
    output reg               good
);
    reg [2*DW-1:0] sample [0:T*64-1];
    reg [2*WL-1:0] result [0:T*64-1];
    initial $readmemh("tb/samples.hex", sample);
    initial $readmemh("tb/results.hex", result);

    // line a of the radix-2^3 graph holds X[k], k = a with its bits reversed; this is line 8 (k mod 8) + k / 8 of the radix-8 graph
    function [5:0] same_result;
        input [5:0] a;
        same_result = (RADIX == 8) ? a : {a[3], a[4], a[5], a[0], a[1], a[2]};
    endfunction

    integer sent, got, errors, clocks, start, first, period, m;
    integer seed;
    initial begin
        v = 1'b0;  s = 0;  done = 1'b0;  good = 1'b0;
        sent = 0;  got = 0;  errors = 0;  clocks = 0;  first = -1;  start = -1;  period = 0;  seed = 64 + P + RADIX;
    end

    always @(negedge clk) if (rst_n && !done) begin         // new inputs between the clock edges
        v = (GAPS == 0) || ($random(seed) & 3) != 0;
        for (m = 0; m < P; m = m + 1)
            s[m*2*DW +: 2*DW] = (sent < T*64/P) ? sample[(sent / (64/P)) * 64 + m * (64/P) + sent % (64/P)] : 0;
    end

    always @(posedge clk) if (rst_n && !done) begin
        if (v && ready) begin
            if (start < 0) start = clocks;
            sent = sent + 1;
        end
        if (ov) begin
            if (got == 0)  first  = clocks - start;
            if (got == 64) period = clocks - start - first;
            for (m = 0; m < P; m = m + 1) begin
                if (o[m*2*WL +: 2*WL] !== result[(got / 64) * 64 + same_result(got % 64)]) errors = errors + 1;
                got = got + 1;
            end
            if (got == T*64) begin
                done = 1'b1;  good = (errors == 0);
                $display("%s %4d results, %0d errors, first result at clock %0d, %0d clocks per transform",
                         NAME, got, errors, first, period);
            end
        end
        clocks = clocks + 1;
    end
endmodule
