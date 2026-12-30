"""Run the module with a small test host: click its button, then close its window.

The host is not Xila. It gives a handle to each new object, records the texts and
returns 0 for all other graphics calls.
"""

from pathlib import Path
import re
import struct
import sys

from wasmtime import Engine, ExitTrap, Func, FuncType, Linker, Module, Store, ValType, WasiConfig

HEADER = Path("target/sdk/include/xila/graphics.h").read_text()
CALLS = {int(number): name for name, number in re.findall(r"FUNCTION_CALL_(\w+) = (\d+)", HEADER)}
CLICKED = int(re.search(r"EVENT_CODE_CLICKED = (\d+)", HEADER)[1])
CLOSE_REQUESTED = int(re.search(r"EVENT_CLOSE_REQUESTED (\d+)", HEADER)[1])

objects = []
texts = {}
events = []


def graphics_call(caller, function, *words):
    memory = caller["memory"]
    result = words[8]
    match CALLS[function]:
        case "WINDOW_POP_EVENT":
            kind = events.pop(0)
            target = objects.index("BUTTON_CREATE") + 1 if kind == CLICKED else 0
            memory.write(caller, struct.pack("<HBBII20x", 32, 1, 1, kind, target), words[2])
            memory.write(caller, struct.pack("<I", 32), words[4])
        case "LABEL_SET_TEXT":
            text = bytes(memory.read(caller, words[1]))
            texts[words[0]] = text[: text.index(0)].decode()
        case name if name.endswith("_CREATE"):
            objects.append(name)
            memory.write(caller, struct.pack("<I", len(objects)), result)
    return 0


def run(module):
    events.extend([CLICKED, CLOSE_REQUESTED])
    engine = Engine()
    store = Store(engine)
    wasi = WasiConfig()
    # Xila gives the path of the module as the first argument.
    wasi.argv = [f"/applications/executables/{Path(module).name}"]
    store.set_wasi(wasi)
    linker = Linker(engine)
    linker.define_wasi()
    signature = FuncType([ValType.i32()] * 10, [ValType.i32()])
    linker.define(store, "xila_v1", "graphics_call", Func(store, signature, graphics_call, access_caller=True))
    instance = linker.instantiate(store, Module.from_file(engine, module))
    try:
        instance.exports(store)["_start"](store)
    except ExitTrap as exit:
        return exit.code
    return 0


status = run(sys.argv[1])
print(f"status {status}, texts {list(texts.values())}")
sys.exit(status != 0 or "Button presses: 1" not in texts.values())
