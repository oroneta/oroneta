"""Convert the original weights to ONNX. Run it once, in a throwaway environment: the runtime never needs torch.

    pip install torch==2.5.1 torchvision==0.20.1 onnx==1.17.0 ultralytics==8.3.50 \
                faster-coco-eval PyYAML tensorboard scipy calflops transformers
    python tools/export_models.py dfine --src D-FINE/ --weights dfine_n_coco.pth --out models/dfine_n_coco.onnx
    python tools/export_models.py fire  --weights FireGuardBestModel.pt          --out models/fireguard_v3.onnx

`fire` imports ultralytics, which is AGPL-3.0. That is one reason why it is kept out of the runtime. See MODELS.md.
"""
import argparse
import os
import shutil
import sys


def dfine(src, weights, out, config="configs/dfine/dfine_hgnetv2_n_coco.yml"):
    os.chdir(src)
    sys.path.insert(0, src)
    import torch
    from src.core import YAMLConfig

    cfg = YAMLConfig(config)
    cfg.yaml_cfg["HGNetv2"]["pretrained"] = False
    state = torch.load(weights, map_location="cpu", weights_only=True)
    cfg.model.load_state_dict(state["ema"]["module"] if "ema" in state else state["model"])

    class Deploy(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.model, self.post = cfg.model.deploy(), cfg.postprocessor.deploy()

        def forward(self, images, sizes):
            return self.post(self.model(images), sizes)

    net = Deploy().eval()
    # One image at a time. The original script traces 32, which does not fit in a small computer.
    args = (torch.rand(1, 3, 640, 640), torch.tensor([[640, 640]]))
    with torch.no_grad():
        net(*args)
        torch.onnx.export(net, args, out, opset_version=16, do_constant_folding=True,
                          input_names=["images", "orig_target_sizes"], output_names=["labels", "boxes", "scores"])


def fire(weights, out):
    import tempfile

    from ultralytics import YOLO

    with tempfile.TemporaryDirectory() as tmp:  # Ultralytics writes next to the weights: work on a copy
        copy = shutil.copy(weights, tmp)
        net = YOLO(copy)
        print("classes", net.names, "| trained at", net.overrides.get("imgsz"), "| from", net.ckpt["train_args"].get("model"))
        shutil.move(net.export(format="onnx", dynamic=True, simplify=False, opset=16), out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("which", choices=["dfine", "fire"])
    p.add_argument("--src")
    p.add_argument("--config", help="of the model, when it is not D-FINE-N with the classes of COCO")
    p.add_argument("--weights", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    a.weights, a.out = os.path.abspath(a.weights), os.path.abspath(a.out)
    dfine(os.path.abspath(a.src), a.weights, a.out, *([os.path.abspath(a.config)] if a.config else [])) if a.which == "dfine" else fire(a.weights, a.out)
    import onnx

    onnx.checker.check_model(onnx.load(a.out))
    print("written", a.out, os.path.getsize(a.out), "bytes")
