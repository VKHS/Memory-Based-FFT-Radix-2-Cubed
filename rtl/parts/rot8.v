// Rotation by W8^e = exp(-j 2 pi e / 8) for e = 0, 1, 2, 3. It needs adders but no multiplier.
//
//   e = 0    z
//   e = 1    (1 - j) z / sqrt 2       two additions, then two constant factors
//   e = 2    -j z                     the parts change places and one sign turns
//   e = 3    -j times the result of e = 1
//
// The constant 1 / sqrt 2 is 181 / 256, and 181 a takes three additions:
//   5 a = a + 4 a,    165 a = 5 a + 32 * 5 a,    181 a = 165 a + 16 a.
`timescale 1ns / 1ps

module rot8 #(
    parameter WL = 23
) (
    input  wire [2*WL-1:0] z,
    input  wire [1:0]      e,
    output wire [2*WL-1:0] y
);
    localparam signed [WL+8:0] HALF = 128;
    function [WL-1:0] by_sqrt_half;         // 181 a / 256, rounded
        input        [WL:0]   a;
        reg   signed [WL+8:0] a1, a5, a165, a181;
        begin
            a1   = {{8{a[WL]}}, a};
            a5   = a1   + (a1 <<< 2);
            a165 = a5   + (a5 <<< 5);
            a181 = a165 + (a1 <<< 4) + HALF;
            by_sqrt_half = a181[WL+7:8];
        end
    endfunction

    wire signed [WL-1:0] re = z[2*WL-1:WL];
    wire signed [WL-1:0] im = z[WL-1:0];
    wire signed [WL:0]   sum = re + im;
    wire signed [WL:0]   dif = im - re;
    wire signed [WL-1:0] p   = by_sqrt_half(sum);
    wire signed [WL-1:0] q   = by_sqrt_half(dif);

    assign y = (e == 2'd0) ? z        :
               (e == 2'd1) ? {p, q}   :
               (e == 2'd2) ? {im, -re} : {q, -p};
endmodule
