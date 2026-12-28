// The radix-8 butterfly as one closed block: an 8-point DFT, y_k = sum of x_m W8^(m k).
//
// Inside are the three levels of radix 2^3 (24 complex adders, two W8 rotators). From outside only the
// eight inputs and the eight results can be reached, so nothing between the levels can wait or be shared.
`timescale 1ns / 1ps

module butterfly8 #(
    parameter WL = 23
) (
    input  wire [2*WL-1:0] x0, x1, x2, x3, x4, x5, x6, x7,
    output wire [2*WL-1:0] y0, y1, y2, y3, y4, y5, y6, y7
);
    wire [8*2*WL-1:0] u, v;
    level8 #(.WL(WL), .D(4)) level_1 (.x({x7, x6, x5, x4, x3, x2, x1, x0}), .y(u));
    level8 #(.WL(WL), .D(2)) level_2 (.x(u), .y(v));
    level8 #(.WL(WL), .D(1)) level_3 (.x(v), .y({y7, y3, y5, y1, y6, y2, y4, y0}));   // bits of k reversed
endmodule
