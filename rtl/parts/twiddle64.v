// The full twiddle factor: y = z * W64^e with W64 = exp(-j 2 pi / 64), one complex multiplier.
//
// The table holds the first quarter of the circle, 1.0 = 2^16. The upper two bits of e turn it by 90 degrees.
// Four real multiplications of WL x 18 bits: with WL up to 25 each one fits into one DSP48 block.
`timescale 1ns / 1ps

module twiddle64 #(
    parameter WL = 23
) (
    input  wire [2*WL-1:0] z,
    input  wire [5:0]      e,
    output wire [2*WL-1:0] y
);
    reg signed [17:0] c0, s0, c, s;         // W64^e = c - j s
    always @* begin
        case (e[3:0])
            4'd0 : begin c0 = 18'sd65536; s0 = 18'sd0;     end
            4'd1 : begin c0 = 18'sd65220; s0 = 18'sd6424;  end
            4'd2 : begin c0 = 18'sd64277; s0 = 18'sd12785; end
            4'd3 : begin c0 = 18'sd62714; s0 = 18'sd19024; end
            4'd4 : begin c0 = 18'sd60547; s0 = 18'sd25080; end
            4'd5 : begin c0 = 18'sd57798; s0 = 18'sd30893; end
            4'd6 : begin c0 = 18'sd54491; s0 = 18'sd36410; end
            4'd7 : begin c0 = 18'sd50660; s0 = 18'sd41576; end
            4'd8 : begin c0 = 18'sd46341; s0 = 18'sd46341; end
            4'd9 : begin c0 = 18'sd41576; s0 = 18'sd50660; end
            4'd10: begin c0 = 18'sd36410; s0 = 18'sd54491; end
            4'd11: begin c0 = 18'sd30893; s0 = 18'sd57798; end
            4'd12: begin c0 = 18'sd25080; s0 = 18'sd60547; end
            4'd13: begin c0 = 18'sd19024; s0 = 18'sd62714; end
            4'd14: begin c0 = 18'sd12785; s0 = 18'sd64277; end
            4'd15: begin c0 = 18'sd6424;  s0 = 18'sd65220; end
        endcase
        case (e[5:4])
            2'd0: begin c =  c0; s =  s0; end
            2'd1: begin c = -s0; s =  c0; end
            2'd2: begin c = -c0; s = -s0; end
            2'd3: begin c =  s0; s = -c0; end
        endcase
    end

    wire signed [WL-1:0]  re = z[2*WL-1:WL];
    wire signed [WL-1:0]  im = z[WL-1:0];
    wire signed [WL+18:0] pr = re * c + im * s + 32768;       // + 1/2, then the fraction is cut off
    wire signed [WL+18:0] pi = im * c - re * s + 32768;
    assign y = {pr[WL+15:16], pi[WL+15:16]};
endmodule
