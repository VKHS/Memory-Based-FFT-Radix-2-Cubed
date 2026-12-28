// One level of the open radix-8 butterfly on eight lines.
//
//   D = 4  level I     pairs 4 lines apart, then -j on the lines 6 and 7
//   D = 2  level II    pairs 2 lines apart, then -j on line 3, W8 on line 5 and W8^3 on line 7
//   D = 1  level III   pairs of neighbours, no rotation
//
// Four radix-2 butterflies, that is 8 complex adders. After level III line m holds the result k = m with its bits reversed.
`timescale 1ns / 1ps

module level8 #(
    parameter WL = 23,
    parameter D  = 4
) (
    input  wire [8*2*WL-1:0] x,             // line m at x[m*2*WL +: 2*WL]
    output wire [8*2*WL-1:0] y
);
    localparam CW = 2 * WL;                 // one complex word
    wire [8*CW-1:0] r;

    genvar m;
    generate
        for (m = 0; m < 8; m = m + 1) begin : line
            if ((m & D) == 0) begin : pair
                radix2 #(.WL(WL)) bf (
                    .a(x[m*CW +: CW]), .b(x[(m+D)*CW +: CW]),
                    .s(r[m*CW +: CW]), .d(r[(m+D)*CW +: CW]));
            end
            // exponent of W8 behind this level, from the bits m2 m1 m0 of the line
            localparam integer E = (D == 4) ? 2 * ((m >> 2) & (m >> 1) & 1) :
                                   (D == 2) ? (m & 1) * (((m >> 2) & 1) + 2 * ((m >> 1) & 1)) : 0;
            if (E == 0) begin : keep
                assign y[m*CW +: CW] = r[m*CW +: CW];
            end else begin : turn
                rot8 #(.WL(WL)) rot (.z(r[m*CW +: CW]), .e(E[1:0]), .y(y[m*CW +: CW]));
            end
        end
    endgenerate
endmodule
