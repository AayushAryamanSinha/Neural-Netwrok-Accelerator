module requantization_array #(parameter int SIZE = 8, SHIFT = 24)
                             (clk, reset, valid_in, acc_in, bias,
                              multiplier, data_out, valid_out);

    input logic clk, reset, valid_in;

    input logic signed [31:0] acc_in [0:SIZE-1];
    input logic signed [31:0] bias [0:SIZE-1];

    input logic [15:0] multiplier;

    output wire signed [7:0] data_out [0:SIZE-1];
    output wire valid_out;

    // Internal valid signals
    wire valid_wire [0:SIZE-1];

    genvar i;

    generate

        for(i = 0; i < SIZE; i = i + 1) begin : gen_req

            requantization #(.SHIFT(SHIFT)) req (

                .clk(clk),
                .reset(reset),
                .valid_in(valid_in),
                .acc_in(acc_in[i]),
                .bias(bias[i]),
                .multiplier(multiplier),
                .data_out(data_out[i]),
                .valid_out(valid_wire[i])

            ); 
        end

    endgenerate 

    assign valid_out = valid_wire[0];

endmodule 
