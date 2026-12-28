// Writes the content of every register and every memory word of six machines at every clock, for a comparison with the
// simulated models of models/ (tests/test_rtl.py). Three transforms of tb/samples.hex, no pauses, PIPE = 0.
//
// One line per clock:   machine clock words, the first word of the list in the lowest bits
`timescale 1ns / 1ps

module tb_registers;
    localparam DW = 16, CW = 48, T = 3;       // a word of 46 bits is written as 12 hexadecimal digits
    reg clk = 1'b0, rst_n = 1'b0;
    always #5 clk = !clk;

    reg [2*DW-1:0] sample [0:8*64-1];
    integer f, t1, tm, t8, k;
    initial begin
        $readmemh("tb/samples.hex", sample);
        f = $fopen("registers.txt", "w");
        t1 = 0;  tm = 0;  t8 = 0;
        repeat (4) @(posedge clk);
        #1 rst_n = 1'b1;
        #((T * 200 + 80) * 10) $fclose(f);
        $finish;
    end

    // the same sample stream for all machines; the memory-based ones take it when they are ready
    reg  [2*DW-1:0]   s1, sm [0:2];
    reg  [8*2*DW-1:0] s8;
    integer           n [0:2];
    wire [2:0]        ready;
    initial begin n[0] = 0;  n[1] = 0;  n[2] = 0; end
    always @(negedge clk) begin
        s1 = sample[t1 % (T*64)];
        for (k = 0; k < 3; k = k + 1) sm[k] = sample[n[k] % (T*64)];
        for (k = 0; k < 8; k = k + 1) s8[k*2*DW +: 2*DW] = sample[((t8 / 8) % T) * 64 + 8 * k + t8 % 8];
    end

    fft64_r8_pipeline     r8  (.clk(clk), .rst_n(rst_n), .in_valid(1'b1), .in(s1), .out_valid(), .out());
    fft64_r23_pipeline    r23 (.clk(clk), .rst_n(rst_n), .in_valid(1'b1), .in(s1), .out_valid(), .out());
    fft64_r8_pipeline_mdc mdc (.clk(clk), .rst_n(rst_n), .in_valid(1'b1), .in(s8), .out_valid(), .out());
    fft64_r8_memory       m8  (.clk(clk), .rst_n(rst_n), .in_valid(1'b1), .in_ready(ready[0]), .in(sm[0]), .out_valid(), .out());
    fft64_r23_memory      m23 (.clk(clk), .rst_n(rst_n), .in_valid(1'b1), .in_ready(ready[1]), .in(sm[1]), .out_valid(), .out());
    fft64_r23_memory_1    m1  (.clk(clk), .rst_n(rst_n), .in_valid(1'b1), .in_ready(ready[2]), .in(sm[2]), .out_valid(), .out());

    // ---- the registers as one long word ---------------------------------------------------------------
    wire [63*CW-1:0] w_r8, w_r23;
    wire [56*CW-1:0] w_mdc;
    wire [64*CW-1:0] w_m8, w_m23, w_m1;
    wire [7*CW-1:0]  w_e1;
    genvar i, j;
    generate
        for (j = 1; j <= 7; j = j + 1) begin : gate                 // delay 1 is next to the output, oldest word first
            for (i = 0; i < 8; i = i + 1) begin : place
                assign w_r8[((j-1)*8+i)*CW +: CW] = {2'b00, r8.stage_1.gate[j].hold.belt.place[7-i]};
            end
            assign w_r8[(56+j-1)*CW +: CW] = {2'b00, r8.stage_2.gate[j].hold.belt.place[0]};
        end
        for (i = 0; i < 32; i = i + 1) begin : l1 assign w_r23[i*CW +: CW] = {2'b00, r23.stage_1.level_1.hold.belt.place[31-i]}; end
        for (i = 0; i < 16; i = i + 1) begin : l2 assign w_r23[(32+i)*CW +: CW] = {2'b00, r23.stage_1.level_2.hold.belt.place[15-i]}; end
        for (i = 0; i < 8;  i = i + 1) begin : l3 assign w_r23[(48+i)*CW +: CW] = {2'b00, r23.stage_1.level_3.hold.belt.place[7-i]};  end
        for (i = 0; i < 4;  i = i + 1) begin : l4 assign w_r23[(56+i)*CW +: CW] = {2'b00, r23.stage_2.level_1.hold.belt.place[3-i]};  end
        for (i = 0; i < 2;  i = i + 1) begin : l5 assign w_r23[(60+i)*CW +: CW] = {2'b00, r23.stage_2.level_2.hold.belt.place[1-i]};  end
        assign w_r23[62*CW +: CW] = {2'b00, r23.stage_2.level_3.hold.belt.place[0]};

        for (j = 1; j < 8; j = j + 1) begin : lane                  // lane j waits j clocks in front of the switch
            for (i = 0; i < j; i = i + 1) begin : place
                assign w_mdc[(j*(j-1)/2+i)*CW +: CW] = {2'b00, mdc.lane[j].front.belt.place[j-1-i]};
            end
            for (i = 0; i < 8 - j; i = i + 1) begin : place2        // lane j - 1 waits 8 - j clocks behind it
                assign w_mdc[(28+(j-1)*(16-j)/2+i)*CW +: CW] = {2'b00, mdc.lane[j-1].behind.belt.place[7-j-i]};
            end
        end

        for (j = 0; j < 8; j = j + 1) begin : bank                  // word i of bank j
            for (i = 0; i < 8; i = i + 1) begin : word
                assign w_m8 [(8*j+i)*CW +: CW] = {2'b00, m8.memory[j].ram.word[i]};
                assign w_m23[(8*j+i)*CW +: CW] = {2'b00, m23.memory[j].ram.word[i]};
            end
        end
        for (i = 0; i < 64; i = i + 1) begin : word1 assign w_m1[i*CW +: CW] = {2'b00, m1.ram.word[i]}; end
        for (i = 0; i < 4;  i = i + 1) begin : e1 assign w_e1[i*CW +: CW] = {2'b00, m1.the_only_one.level_1.hold.belt.place[3-i]}; end
        for (i = 0; i < 2;  i = i + 1) begin : e2 assign w_e1[(4+i)*CW +: CW] = {2'b00, m1.the_only_one.level_2.hold.belt.place[1-i]}; end
        assign w_e1[6*CW +: CW] = {2'b00, m1.the_only_one.level_3.hold.belt.place[0]};
    endgenerate

    always @(posedge clk) if (rst_n) begin
        $fwrite(f, "r8sdf %0d %h\n", t1, w_r8);
        $fwrite(f, "r23sdf %0d %h\n", t1, w_r23);
        $fwrite(f, "r8mdc %0d %h\n", t8, w_mdc);
        $fwrite(f, "memory8 %0d %h %b %b %0d\n",    m8.run ? m8.stage * 8 + m8.c : -1, w_m8, m8.run, m8.go, m8.n);
        $fwrite(f, "memory23 %0d %h %b %b %0d\n",   m23.run ? m23.stage * 8 + m23.c : -1, w_m23, m23.run, m23.go, m23.n);
        $fwrite(f, "memory1 %0d %h %b %h %0d\n",    m1.run ? m1.c : -1, w_m1, m1.run, w_e1, m1.n);
        t1 = t1 + 1;  t8 = t8 + 1;
        if (ready[0]) n[0] = n[0] + 1;
        if (ready[1]) n[1] = n[1] + 1;
        if (ready[2]) n[2] = n[2] + 1;
    end
endmodule
