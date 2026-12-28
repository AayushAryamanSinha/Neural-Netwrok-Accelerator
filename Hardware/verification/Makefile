SIM = verilator
TOPLEVEL_LANG = verilog

# defualt module and size
DUT ?= processing_element
SIZE ?= 2

# separate build directories stopping from reusing same compliation for different sizes
SIM_BUILD = $(HOME)/tpu_sim_build/$(DUT)_$(SIZE)

# processing element verification
ifeq ($(DUT),processing_element)

    VERILOG_SOURCES = ../rtl/processing_element.sv

    COCOTB_TOPLEVEL = processing_element
    COCOTB_TEST_MODULES = test_processing_element

endif

# Systolic array verification
ifeq ($(DUT),systolic_array)

    VERILOG_SOURCES = ../rtl/processing_element.sv
    VERILOG_SOURCES += ../rtl/systolic_array.sv

    COCOTB_TOPLEVEL = systolic_array
    COCOTB_TEST_MODULES = test_systolic_array

    COMPILE_ARGS += -GSIZE=$(SIZE)

endif 

# Input skew verification
ifeq ($(DUT),input_skew)

    VERILOG_SOURCES = ../rtl/input_skew.sv

    COCOTB_TOPLEVEL = input_skew
    COCOTB_TEST_MODULES = test_input_skew

    COMPILE_ARGS += -GSIZE=$(SIZE)

endif 


# integrated matrix multiplier verification
ifeq ($(DUT),matrix_multiplier)

    VERILOG_SOURCES = ../rtl/processing_element.sv
    VERILOG_SOURCES += ../rtl/systolic_array.sv
    VERILOG_SOURCES += ../rtl/input_skew.sv
    VERILOG_SOURCES += ../rtl/matrix_multiplier.sv

    COCOTB_TOPLEVEL = matrix_multiplier
    COCOTB_TEST_MODULES = test_matrix_multiplier

    COMPILE_ARGS += -GSIZE=$(SIZE)

endif 

# Requantization verification
ifeq ($(DUT),requantization)

    VERILOG_SOURCES = ../rtl/requantization.sv

    COCOTB_TOPLEVEL = requantization
    COCOTB_TEST_MODULES = test_requantization

endif 

# Requantization array verification
ifeq ($(DUT),requantization_array)

    VERILOG_SOURCES = ../rtl/requantization.sv
    VERILOG_SOURCES += ../rtl/requantization_array.sv

    COCOTB_TOPLEVEL = requantization_array
    COCOTB_TEST_MODULES = test_requantization_array

    COMPILE_ARGS += -GSIZE=$(SIZE)

endif

# Weight memory verification
ifeq ($(DUT),weight_memory)

    VERILOG_SOURCES = ../rtl/weight_memory.sv

    COCOTB_TOPLEVEL = weight_memory
    COCOTB_TEST_MODULES = test_weight_memory

    COMPILE_ARGS += -GMEM_FILE=\"../memory/weights.mem\"

endif 

# Bias memory verification
ifeq ($(DUT),bias_memory)

    VERILOG_SOURCES = ../rtl/bias_memory.sv

    COCOTB_TOPLEVEL = bias_memory
    COCOTB_TEST_MODULES = test_bias_memory

    COMPILE_ARGS += -GMEM_FILE=\"../memory/bias.mem\"

endif 

ifeq ($(DUT),activation_memory) 

    VERILOG_SOURCES = ../rtl/activation_memory.sv

    COCOTB_TOPLEVEL = activation_memory
    COCOTB_TEST_MODULES = test_activation_memory

endif 

# Controller verification
ifeq ($(DUT),controller)

    VERILOG_SOURCES = ../rtl/controller.sv

    COCOTB_TOPLEVEL = controller
    COCOTB_TEST_MODULES = test_controller

endif


# Full chip verification
ifeq ($(DUT),tpu)

    VERILOG_SOURCES = ../rtl/processing_element.sv
    VERILOG_SOURCES += ../rtl/systolic_array.sv
    VERILOG_SOURCES += ../rtl/input_skew.sv
    VERILOG_SOURCES += ../rtl/matrix_multiplier.sv
    VERILOG_SOURCES += ../rtl/requantization.sv
    VERILOG_SOURCES += ../rtl/requantization_array.sv
    VERILOG_SOURCES += ../rtl/weight_memory.sv
    VERILOG_SOURCES += ../rtl/bias_memory.sv
    VERILOG_SOURCES += ../rtl/activation_memory.sv
    VERILOG_SOURCES += ../rtl/controller.sv
    VERILOG_SOURCES += ../rtl/tpu.sv

    COCOTB_TOPLEVEL = tpu
    COCOTB_TEST_MODULES = test_tpu

endif

# Waveform generation
EXTRA_ARGS += --trace --trace-structs

include $(shell cocotb-config --makefiles)/Makefile.sim