"""From datasets to a model in the runtime, with one command. It needs a computer with an NVIDIA GPU.

    python training/run.py --data /data --test /data/final --dfine /src/D-FINE --base /weights/dfine_s_coco.pth --work /work

It prepares the pictures, looks for copies between parts, trains, exports to ONNX, chooses thresholds and judges.
The model goes to vision/models only if every figure of accept.json is met. Install first: training/requirements.txt

    python training/run.py --check --dfine /src/D-FINE --work /tmp/check --media DIR

runs the same steps in minutes on a processor, with a few frames and random weights. It proves the steps, not a model.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from prepare import prepare  # noqa: E402

SIZES = {"n": "configs/dfine/custom/dfine_hgnetv2_n_custom.yml", "s": "configs/dfine/custom/dfine_hgnetv2_s_custom.yml"}


def settings(a, work, classes, epochs, batch) -> Path:
    """The D-FINE settings file of this run. JSON is also YAML."""
    last = max(1, round(epochs * 0.9))  # the last tenth without strong changes to the pictures
    part = lambda p: {"img_folder": str(work / p), "ann_file": str(work / p / "boxes.json")}
    rate = batch / 64  # the published learning rates are for 64 pictures (S) or 128 (N) at a time
    if a.size == "n":
        rate /= 2
    base, body = {"n": (0.0008, 0.0004), "s": (0.0004, 0.0002)}[a.size]
    config = {
        "__include__": [str(Path(a.dfine).resolve() / SIZES[a.size])],
        "output_dir": str(work / "out"), "num_classes": len(classes), "remap_mscoco_category": False, "epochs": epochs, "checkpoint_freq": 10, "print_freq": 20,
        "HGNetv2": {"pretrained": False},  # never download weights by itself
        "optimizer": {"type": "AdamW", "lr": base * rate, "betas": [0.9, 0.999], "weight_decay": 0.0001, "params": [
            {"params": "^(?=.*backbone)(?!.*norm|bn).*$", "lr": body * rate},
            {"params": "^(?=.*backbone)(?=.*norm|bn).*$", "lr": body * rate, "weight_decay": 0.0},
            {"params": "^(?=.*(?:encoder|decoder))(?=.*(?:norm|bn|bias)).*$", "weight_decay": 0.0}]},
        "train_dataloader": {"total_batch_size": batch, "num_workers": a.workers, "dataset": {**part("train"), "transforms": {"policy": {"epoch": last}}}, "collate_fn": {"stop_epoch": last}},
        "val_dataloader": {"total_batch_size": batch, "num_workers": a.workers, "dataset": part("val")},
    }
    path = work / "settings.yml"
    path.write_text(json.dumps(config, indent=1))
    return path


def step(name, command, **kw):
    print(f"\n== {name}", flush=True)
    start = time.time()
    subprocess.run([str(c) for c in command], check=True, **kw)
    print(f"   {time.time() - start:.0f} s", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", type=Path, help="folder with one folder for each dataset of datasets.json")
    p.add_argument("--test", type=Path, help="folder of the final test: clips.json and quiet/")
    p.add_argument("--dfine", type=Path, required=True, help="source of D-FINE, commit c09540b")
    p.add_argument("--base", type=Path, help="weights to start from: dfine_s_coco.pth or dfine_n_coco.pth")
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--size", choices=SIZES, default="s")
    p.add_argument("--epochs", type=int, default=50)
    p.add_argument("--batch", type=int, default=32)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--device", default="cuda")
    p.add_argument("--holdout", action="append", default=[], help="place used only for the test. Can be repeated")
    p.add_argument("--check", action="store_true", help="prove the steps with a tiny set. The result is not a model")
    p.add_argument("--media", type=Path, help="with --check: folder with the two old fire videos and photos")
    a = p.parse_args()
    a.work = a.work.resolve()
    a.work.mkdir(parents=True, exist_ok=True)
    config = json.loads((HERE / "datasets.json").read_text())
    limits = json.loads((HERE / "accept.json").read_text())
    if a.check:
        from tiny import make
        config, a.data, a.test = make(a.media, a.work / "tiny", config["classes"])
        a.size, a.epochs, a.batch, a.workers, a.device, a.base, a.holdout = "n", 2, 2, 0, "cpu", None, []
    elif not (a.data and a.test and a.base and a.holdout):
        p.error("--data, --test, --base and one --holdout or more are needed")

    print("== prepare", flush=True)
    print(json.dumps(prepare(a.data.resolve(), a.work, config, a.holdout), indent=1))
    shutil.rmtree(a.work / "out", ignore_errors=True)  # a best_stg*.pth of an earlier run would be taken for ours
    yml = settings(a, a.work, config["classes"], a.epochs, a.batch)
    train = [sys.executable, "train.py", "-c", yml, "-d", a.device, "--seed", "0"]
    train += ["-t", a.base.resolve()] if a.base else []
    train += ["--use-amp"] if a.device.startswith("cuda") else []
    step("train", train, cwd=a.dfine)
    best = next((f for f in (a.work / "out" / n for n in ("best_stg2.pth", "best_stg1.pth", "last.pth")) if f.exists()), None)
    if not best:
        sys.exit("The training left no weights")
    onnx = a.work / "fire.onnx"
    step(f"export {best.name}", [sys.executable, HERE.parent / "tools/export_models.py", "dfine", "--src", a.dfine, "--config", yml, "--weights", best, "--out", onnx])

    print("\n== judge", flush=True)
    from evaluate import evaluate  # after the export, so that both do not share memory
    from oroneta_vision.detect import FIRE, DFine
    model = DFine(onnx, names={i: n for i, n in enumerate(config["classes"]) if n in FIRE.values()})
    result = evaluate(model, a.work, a.test.resolve(), limits, 0.01 if a.check else None)
    (a.work / "result.json").write_text(json.dumps(result, indent=1))
    for what, wanted, got, verdict in result["figures"]:
        print(f"{verdict:16} {what}: {got} (wanted: {wanted})")
    if a.check:
        print("\nThe steps work. This is NOT a model: random weights and a few frames.")
        return
    if not result["accepted"]:
        sys.exit("\nNot accepted. Nothing was installed.")
    about = {"classes": config["classes"], "thresholds": {c: t for c, t in result["thresholds"].items() if t is not None}, "base": f"D-FINE-{a.size.upper()}, Apache-2.0",
             "sha256": hashlib.sha256(onnx.read_bytes()).hexdigest(), "figures": result["figures"], "credits": sorted({d["credit"] for d in config["datasets"] if d["approved"]})}
    models = HERE.parent / "models"
    shutil.copy(onnx, models / "fire.onnx")
    (models / "fire.json").write_text(json.dumps(about, indent=1))  # last: the runtime looks for this one
    print(f"\nAccepted and installed in {models}")


if __name__ == "__main__":
    main()
