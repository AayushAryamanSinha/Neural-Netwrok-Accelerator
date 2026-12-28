module tpu #(parameter WEIGHT_FILE = "../memory/weights.mem", parameter BIAS_FILE = "../memory/bias.mem", parameter int SIZE = 8, parameter int DATA_WIDTH = 8, parameter int ACC_WIDTH = 32)(clk, reset, start, load_enable, load_line, load_data, score_valid, score_index, scores, done); 

    input logic clk, reset, start; 

    //getting data 

    input logic load_enable; 
    input logic [9:0] load_line; 
    input logic [63:0] load_data; 

    // output 

    output logic score_valid, done; 
    output logic [3:0] score_index; 
    output logic signed [31:0] scores [0:7]; 

    // controller signals 

    logic enable, clear_acc, read_enable, feeding; 
    logic send_valid, result_valid, write_enable; 
    logic [9:0] read_line; 
    logic [13:0] weight_line; 
    logic [4:0] bias_line; 
    logic [2:0] send_row; 
    logic [6:0] write_line; 
    logic [1:0] layer; 

    controller ctrl (.clk(clk), .reset(reset), .start(start), .result_valid(result_valid), .enable(enable), .clear_acc(clear_acc), .read_enable(read_enable), .feeding(feeding), .read_line(read_line), .weight_line(weight_line), .bias_line(bias_line), .send_valid(send_valid), .send_row(send_row), .write_enable(write_enable), .write_line(write_line), .score_valid(score_valid), .score_index(score_index), .layer(layer), .done(done)); 
    
    logic [63:0] weight_data; 

    weight_memory #(.MEM_FILE(WEIGHT_FILE)) weights (.clk(clk), .enable(read_enable), .addr(weight_line), .data_out(weight_data)); 

    logic [255:0] bias_data; 

    bias_memory #(.MEM_FILE(BIAS_FILE)) biases (.clk(clk), .enable(read_enable), .addr(bias_line), .data_out(bias_data));   


    logic [63:0] activation_data;
    logic [63:0] result_data;  
    logic [63:0] pixel_neurons; 
    logic [63:0] layer0_neurons; 
    logic [63:0] layer1_neurons; 
    logic layer0_write, layer1_write; 


    //write line is 7 bits which is the same size as layer0 (128 lines) thus it fits. layer1 is 64 lines so it only needs 6 bits

    //module activation_memory #(parameter int DEPTH = 784, parameter int DATA_WIDTH = 64)(clk, write_enable, write_addr, write_data, read_enable, read_addr, read_data); 
    activation_memory #(.DEPTH(784), .DATA_WIDTH(64)) pixels (.clk(clk), .write_enable(load_enable), .write_addr(load_line), .write_data(load_data), .read_enable(read_enable), .read_addr(read_line), .read_data(pixel_neurons)); 
    activation_memory #(.DEPTH(128), .DATA_WIDTH(64)) layer0 (.clk(clk), .write_enable(layer0_write), .write_addr(write_line), .write_data(result_data), .read_enable(read_enable), .read_addr(read_line[6:0]), .read_data(layer0_neurons)); 
    activation_memory #(.DEPTH(64), .DATA_WIDTH(64)) layer1 (.clk(clk), .write_enable(layer1_write), .write_addr(write_line[5:0]), .write_data(result_data), .read_enable(read_enable), .read_addr(read_line[5:0]), .read_data(layer1_neurons)); 


    //pick which memory feeds the grid, which memory saves the results, and the scaling number for that layer

    logic [15:0] scale; 

    always_comb begin 

        layer0_write = 0; 
        layer1_write = 0; 

        if(layer == 0) begin 

            activation_data = pixel_neurons; 
            layer0_write = write_enable; 
            scale = 9696; 

        end else if(layer == 1) begin 

            activation_data = layer0_neurons; 
            layer1_write = write_enable; 
            scale = 48812; 

        end else begin 

            //last layer does not save or scale anything 
            activation_data = layer1_neurons; 
            scale = 0; 

        end

    end

    
    logic signed [7:0] a_in [0:7]; 
    logic signed [7:0] b_in [0:7];
    logic signed [31:0] acc_out [0:7][0:7]; 


    genvar i; 

    generate

        for(i = 0; i < 8; i = i + 1) begin: gen_inputs

            always_comb begin

                if(feeding) begin 

                    a_in[i] = weight_data[8*i + 7: 8*i]; 
                    b_in[i] = activation_data[8*i + 7: 8*i]; 

                end else begin 
                    
                    a_in[i] = 0; 
                    b_in[i] = 0; 

                end

            end

        end

    endgenerate


    //module matrix_multiplier #(parameter int SIZE = 8, DATA_WIDTH = 8, ACC_WIDTH = 32)
                                //(clk, reset, enable, clear_acc, a_in, b_in, acc_out);

    matrix_multiplier #(.SIZE(SIZE), .DATA_WIDTH(DATA_WIDTH), .ACC_WIDTH(ACC_WIDTH)) multiplier (.clk(clk), .reset(reset), .enable(enable), .clear_acc(clear_acc), .a_in(a_in), .b_in(b_in), .acc_out(acc_out)); 


    //send one row (one neuron, 8 pictures) at a time to the requantization array

    logic signed [31:0] bias_list [0:7]; 
    logic signed [31:0] row_totals [0:7]; 
    logic signed [31:0] row_bias [0:7]; 
    logic signed [7:0] results [0:7]; 

    generate

        for(i = 0; i < 8; i = i + 1) begin: gen_outputs

            //cut the bias line into 8 separate biases
            assign bias_list[i] = bias_data[32*i + 31: 32*i]; 

            //the row being sent right now, every picture in it gets the same bias
            assign row_totals[i] = acc_out[send_row][i]; 
            assign row_bias[i] = bias_list[send_row]; 

            //pack the 8 small results into one line for the activation memory
            assign result_data[8*i + 7: 8*i] = results[i]; 

            //last layer skips requantization, the score is just total + bias
            assign scores[i] = row_totals[i] + row_bias[i]; 

        end

    endgenerate


    //module requantization_array #(parameter int SIZE = 8, SHIFT = 24)(clk, reset, valid_in, acc_in, bias, multiplier, data_out, valid_out);

    requantization_array #(.SIZE(SIZE)) requant (.clk(clk), .reset(reset), .valid_in(send_valid), .acc_in(row_totals), .bias(row_bias), .multiplier(scale), .data_out(results), .valid_out(result_valid)); 


endmodule 
