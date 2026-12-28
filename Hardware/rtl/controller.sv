module controller (clk, reset, start, result_valid, enable, clear_acc, read_enable, feeding, read_line, weight_line, bias_line, send_valid, send_row, write_enable, write_line, score_valid, score_index, layer, done);

    input logic clk, reset, start;
    input logic result_valid;      // from quantization array      


    output logic enable, clear_acc, read_enable, feeding;
    output logic [9:0] read_line;        // line in the activation memory
    output logic [13:0] weight_line;     // line in weights.mem
    output logic [4:0] bias_line;        // line in bias.mem

    // Rows going into requantization (layers 0 and 1)
    output logic send_valid;
    output logic [2:0] send_row;

    // Results being saved
    output logic write_enable;
    output logic [6:0] write_line;

    // Final scores
    output logic score_valid;
    output logic [3:0] score_index;

    output logic [1:0] layer;            // 0, 1, 2
    output logic done;

    typedef enum logic [2:0] {IDLE, CLEAR, FEED, DRAIN, SEND, SAVE, NEXT, DONE} state_t;

    state_t state;

    logic [9:0] count;                   // line the grid is using now
    logic [3:0] drain_count;
    logic [2:0] row_count;
    logic [1:0] save_count;
    logic [2:0] write_row;
    logic [3:0] round;

    logic [9:0] last_line;
    logic [3:0] last_round;


    always_comb begin

        case(layer)

            2'd0: begin                  // 784 inputs, 128 neurons

                last_line = 10'd783;
                last_round = 4'd15;

            end

            2'd1: begin                  // 128 inputs, 64 neurons

                last_line = 10'd127;
                last_round = 4'd7;

            end

            default: begin               // 64 inputs, 10 neurons

                last_line = 10'd63;
                last_round = 4'd1;

            end

        endcase

    end



    always_ff @(posedge clk) begin

        if(reset) begin

            state <= IDLE;
            count <= '0;
            drain_count <= '0;
            row_count <= '0;
            save_count <= '0;
            round <= '0;
            layer <= '0;
            bias_line <= '0;

        end else begin

            case(state)

                IDLE: begin

                    if(start) begin

                        round <= '0;
                        layer <= '0;
                        bias_line <= '0;
                        state <= CLEAR;

                    end

                end

                CLEAR: begin

                    count <= '0;
                    drain_count <= '0;
                    row_count <= '0;
                    save_count <= '0;
                    state <= FEED;

                end

                FEED: begin

                    if(count == last_line) state <= DRAIN;
                    else count <= count + 1;

                end

                DRAIN: begin

                    if(drain_count == 4'd13) state <= SEND;
                    else drain_count <= drain_count + 1;

                end

                SEND: begin

                    if(row_count == 3'd7) state <= SAVE;
                    else row_count <= row_count + 1;

                end

              
                SAVE: begin

                    if(save_count == 2'd3) state <= NEXT;
                    else save_count <= save_count + 1;

                end

                NEXT: begin

                    bias_line <= bias_line + 1;

                    if(round != last_round) begin

                  
                        round <= round + 1;
                        state <= CLEAR;

                    end else if(layer != 2'd2) begin

                       
                        round <= '0;
                        layer <= layer + 1;
                        state <= CLEAR;

                    end else begin

                        state <= DONE;

                    end

                end

                DONE: state <= IDLE;

                default: state <= IDLE;

            endcase

        end

    end


    always_ff @(posedge clk) begin

        if(reset || state == IDLE) weight_line <= '0;
        else if(read_enable) weight_line <= weight_line + 1;

    end


    always_ff @(posedge clk) begin

        if(reset || state == IDLE) write_row <= '0;
        else if(result_valid) write_row <= write_row + 1;

    end


    always_comb begin

        enable = 0;
        clear_acc = 0;
        read_enable = 0;
        feeding = 0;
        read_line = '0;
        send_valid = 0;
        score_valid = 0;
        done = 0;

        case(state)

            CLEAR: begin

                enable = 1;
                clear_acc = 1;
                read_enable = 1;

            end

            FEED: begin

                enable = 1;
                feeding = 1;
                read_enable = (count != last_line);
                read_line = count + 1;

            end

            DRAIN: enable = 1;

            SEND: begin

                if(layer != 2'd2) send_valid = 1;

                else score_valid = (score_index < 4'd10);

            end

            DONE: done = 1;

            default: ;

        endcase

    end


    assign send_row = row_count;
    assign score_index = {round[0], row_count};

    assign write_enable = result_valid;
    assign write_line = {round, write_row};

endmodule