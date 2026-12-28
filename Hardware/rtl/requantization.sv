module requantization #(parameter int SHIFT = 24)
                       (clk, reset, valid_in, acc_in, bias, multiplier,
                        data_out, valid_out);

    input logic clk, reset, valid_in;

    input logic signed [31:0] acc_in;
    input logic signed [31:0] bias;
    input logic [15:0] multiplier;

    output logic signed [7:0] data_out;
    output logic valid_out;


    // Pipeline registers
    logic signed [32:0] biased_reg;
    logic [15:0] multiplier_reg;
    logic signed [48:0] product_reg;
    logic signed [48:0] shifted_reg;

    // Valid pipeline
    logic valid_0;
    logic valid_1;
    logic valid_2;

    // Sign extended bias addition
    wire signed [32:0] biased_value;

    assign biased_value = $signed({acc_in[31], acc_in})
                        + $signed({bias[31], bias});


    //Bias addition
    always_ff @(posedge clk) begin

        if(reset) begin

            biased_reg <= '0;
            multiplier_reg <= '0;
            valid_0 <= 0;

        end

        else begin

            biased_reg <= biased_value;
            multiplier_reg <= multiplier;
            valid_0 <= valid_in;

        end

    end


    //Multiplication
    always_ff @(posedge clk) begin

        if(reset) begin

            product_reg <= '0;
            valid_1 <= 0;

        end

        else begin

            product_reg <= biased_reg * $signed({1'b0, multiplier_reg});
            valid_1 <= valid_0;

        end

    end


   
    always_ff @(posedge clk) begin

        if(reset) begin

            shifted_reg <= '0;
            valid_2 <= 0;

        end

        else begin

            shifted_reg <= (product_reg + (49'sd1 <<< (SHIFT - 1))) >>> SHIFT;
            valid_2 <= valid_1;

        end

    end


    //ReLU and saturation
    always_ff @(posedge clk) begin

        if(reset) begin

            data_out <= '0;
            valid_out <= 0;

        end

        else begin

            if(shifted_reg < 0) begin

                data_out <= 8'sd0;

            end

            else if(shifted_reg > 127) begin

                data_out <= 8'sd127;

            end

            else begin

                data_out <= shifted_reg[7:0];

            end

            valid_out <= valid_2;

        end

    end

endmodule