module activation_memory #(parameter int DEPTH = 784, parameter int DATA_WIDTH = 64)(clk, write_enable, write_addr, write_data, read_enable, read_addr, read_data); 

    input logic clk, write_enable, read_enable; 
    input logic [DATA_WIDTH-1 :0] write_data; 
    input logic [$clog2(DEPTH) - 1:0] write_addr, read_addr; 
    output logic [DATA_WIDTH-1:0] read_data; 

    (* ram_style = "block" *) 

    logic [DATA_WIDTH-1:0] mem [0:DEPTH-1]; 

    always_ff @(posedge clk) begin 

        if(write_enable) begin     

            mem[write_addr] <= write_data; 

        end 
        
        if (read_enable) begin 

            read_data <= mem[read_addr]; 

        end
    
    end


endmodule 