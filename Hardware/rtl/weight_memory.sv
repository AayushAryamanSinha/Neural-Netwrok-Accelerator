module weight_memory #(parameter int DEPTH = 13696, parameter int DATA_WIDTH = 64, parameter MEM_FILE = "weight.mem")(clk, enable, addr, data_out); 


    input logic clk, enable;

    input logic [$clog2(DEPTH)-1:0] addr;

    output logic [DATA_WIDTH-1:0] data_out;

    (* rom_style = "block" *)
    logic [DATA_WIDTH-1:0] mem [0:DEPTH-1];

    initial begin

        $readmemh(MEM_FILE, mem);

    end

    always_ff @(posedge clk) begin

        if(enable) begin

            data_out <= mem[addr];

        end

    end

endmodule 

