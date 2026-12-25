"""One door for every processor. load() gives an object with .name and .run(inputs) -> outputs, as in the ONNX file.

tensorrt        NVIDIA Jetson, the fast one: ONNX Runtime with TensorRT and 16-bit numbers
tensorrt-fp32   the same with 32 bits: slower, for when the self-test fails with 16
cuda            NVIDIA without TensorRT
cpu             any computer
hailo, rockchip       places kept: our model does not compile for them (COMPUTERS.md), and they need another file
"""
import sys

import onnxruntime as ort

# What ONNX Runtime may use, best first. The rest of the list takes the operations that the first one does not know.
ONNX = {"tensorrt": ["TensorrtExecutionProvider", "CUDAExecutionProvider", "CPUExecutionProvider"],
        "tensorrt-fp32": ["TensorrtExecutionProvider", "CUDAExecutionProvider", "CPUExecutionProvider"],
        "cuda": ["CUDAExecutionProvider", "CPUExecutionProvider"],
        "cpu": ["CPUExecutionProvider"]}


class EngineError(RuntimeError):
    """This processor cannot be used here."""


class _Onnx:
    def __init__(self, name, path, threads, cache):
        if ONNX[name][0] not in ort.get_available_providers():
            raise EngineError(f"{name}: this ONNX Runtime has no {ONNX[name][0]}")
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        extra = {p: {} for p in ONNX[name]}
        if name.startswith("tensorrt"):  # building the engine takes minutes the first time, so it is kept
            extra[ONNX[name][0]] = {"trt_fp16_enable": str(int(name == "tensorrt"))} | ({"trt_engine_cache_enable": "1", "trt_engine_cache_path": str(cache)} if cache else {})
        self.name = name
        self.session = ort.InferenceSession(str(path), options, providers=list(extra), provider_options=list(extra.values()))
        # ONNX Runtime goes to the CPU by itself, and says it only in a log, if the drivers do not load.
        if self.session.get_providers()[0] != ONNX[name][0]:
            raise EngineError(f"{name}: ONNX Runtime could not start it and went to {self.session.get_providers()[0]}")

    def run(self, inputs):
        return self.session.run(None, inputs)


def _place(name):
    def load(path, threads, cache):
        raise EngineError(f"{name}: not made. See COMPUTERS.md")
    return load


# A new processor is one more line here: a function (path, threads, cache) -> object with .name and .run(inputs)
ENGINES = {n: (lambda path, threads, cache, n=n: _Onnx(n, path, threads, cache)) for n in ONNX}
ENGINES |= {n: _place(n) for n in ("hailo", "rockchip")}


def load(path, engine="cpu", threads=0, cache=None):
    """`auto`: the best one that starts. A name: that one or an error, never another one in silence."""
    if engine != "auto":
        return ENGINES[engine](path, threads, cache)
    for name in ONNX:
        try:
            return ENGINES[name](path, threads, cache)
        except EngineError as e:
            print(e, file=sys.stderr)
    raise EngineError("no processor starts")
