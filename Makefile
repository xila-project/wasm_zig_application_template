# `xila-package build` runs this file. `mise run build` gets the header first.
HEADER = target/sdk/include/xila/graphics.h
BINDINGS = target/xila.zig
MODULE = target/xila-wasm-zig-app.wasm

ZIGFLAGS = -target wasm32-wasi -lc -O ReleaseSmall -fstrip --cache-dir target/zig-cache
# The stack and the maximum of the linear memory, in bytes.
ZIGFLAGS += --stack 16384 --max-memory=65536

$(MODULE): $(shell find src -name '*.zig') $(BINDINGS) Makefile mise.toml
	zig build-exe $(ZIGFLAGS) --dep xila -Mroot=src/main.zig -Mxila=$(BINDINGS) -femit-bin=$@

$(BINDINGS): $(HEADER) Makefile mise.toml
	zig translate-c -target wasm32-wasi -lc --cache-dir target/zig-cache $(HEADER) > $@.new
	mv $@.new $@

$(HEADER):
	@echo "Run mise run sdk:download first." >&2; exit 1
