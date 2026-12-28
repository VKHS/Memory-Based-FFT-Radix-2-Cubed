# make sim        all Verilog machines on the same samples, bit by bit (Icarus Verilog)
# make wave       the same, and build/fft64.vcd for a waveform viewer: gtkwave tb/word-19.gtkw
# make lint       strict check of the Verilog code (Verilator)
# make synth      resources of every machine, tb/synthesis.csv (Yosys, a few minutes)
# make vectors    tb/samples.hex and tb/results.hex
# make figures    all figures and films
# make test       all tests
PY    ?= python3
PIPE  ?= 0
SHELF ?= 0
GAPS  ?= 0
TOPS   = fft64_r8_flow_graph fft64_r8_pipeline fft64_r8_pipeline_mdc fft64_r8_memory \
         fft64_r23_flow_graph fft64_r23_pipeline fft64_r23_memory fft64_r23_memory_1
RTL    = $(shell grep '^rtl/' tb/files.f)

.PHONY: sim wave lint synth vectors figures test

sim:
	@mkdir -p build
	iverilog -g2005 -Wall -Ptb_fft64.PIPE=$(PIPE) -Ptb_fft64.SHELF=$(SHELF) -Ptb_fft64.GAPS=$(GAPS) -s tb_fft64 -o build/sim.vvp -f tb/files.f
	vvp -n build/sim.vvp

wave:
	@mkdir -p build
	iverilog -g2005 -Wall -DWAVE -s tb_fft64 -o build/wave.vvp -f tb/files.f
	vvp -n build/wave.vvp

lint:
	@for top in $(TOPS); do for pipe in 0 3; do \
	  verilator --lint-only -Wall -Wno-UNUSEDSIGNAL -GPIPE=$$pipe --top-module $$top $(RTL) && echo "$$top PIPE=$$pipe clean" || exit 1; done; done

synth:
	$(PY) tb/synthesize.py

vectors:
	$(PY) -m models.fixed_point

figures:
	$(PY) -m drawing.build

test:
	$(PY) -m pytest tests
