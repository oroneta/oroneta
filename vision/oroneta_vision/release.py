"""Signed releases of the models, and the way back.

    python -m oroneta_vision.release pack OUT.tar --version 2 --key KEY       at the office: signs what models/ may ship
    python -m oroneta_vision.release install OUT.tar                          on the drone, in its nest
    python -m oroneta_vision.release back                                     returns to the one before
    python -m oroneta_vision.release status

The signature is of ssh-keygen (OpenSSH). The drone has only the public key, in a file that the service cannot write:
`models ssh-ed25519 AAAA...`. A new release is on trial until the service says ready with it once.
If it does not, the next start returns alone to the one before.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

WHO, WHAT = "models", "oroneta-models"  # name and purpose inside the signature: one made for something else is refused
NAME = re.compile(r"^[a-z0-9_]+\.onnx$")
BIGGEST = 500_000_000
MANIFEST, SIGNATURE = "manifest.json", "manifest.json.sig"


class ReleaseError(RuntimeError):
    pass


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while part := f.read(1 << 20):
            h.update(part)
    return h.hexdigest()


def verify(folder, signers) -> dict:
    """The manifest, if the signature and every file are right. It is done at every start, not only when installing."""
    folder = Path(folder)
    try:
        text = (folder / MANIFEST).read_bytes()
        r = subprocess.run(["ssh-keygen", "-Y", "verify", "-f", str(signers), "-I", WHO, "-n", WHAT, "-s", str(folder / SIGNATURE)], input=text, capture_output=True, timeout=20)
        if r.returncode:
            raise ReleaseError("the signature is not valid")
        manifest = json.loads(text)
        for m in manifest["models"]:
            file = folder / m["file"]
            if not NAME.match(m["file"]) or file.is_symlink() or file.stat().st_size != m["size"] or sha256(file) != m["sha256"]:
                raise ReleaseError(f"{m['file']} is not the one that was signed")
    except (OSError, subprocess.TimeoutExpired) as e:
        raise ReleaseError(f"cannot check the models: {e}") from e
    return manifest


class Store:
    """releases/N/ for each version, and state.json: which one is used, the one before, and if it is on trial."""

    def __init__(self, folder, signers):
        self.folder, self.signers = Path(folder), Path(signers)
        self.file = self.folder / "state.json"

    @property
    def state(self):
        try:
            return json.loads(self.file.read_text())
        except FileNotFoundError:
            return {"now": None, "before": None, "trial": False, "tries": 0, "newest": 0}

    def _write(self, **change):
        new = self.file.with_suffix(".new")
        with open(new, "w") as f:
            json.dump({**self.state, **change}, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(new, self.file)  # whole or nothing, also if the power is cut

    def path(self, version):
        return self.folder / "releases" / str(version)

    def install(self, package):
        (self.folder / "releases").mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(dir=self.folder / "releases", prefix="new-"))
        try:
            with tarfile.open(package, "r:") as tar:
                for m in tar:  # one by one: nothing of the package chooses where it is written
                    if not m.isreg() or not (NAME.match(m.name) or m.name in (MANIFEST, SIGNATURE)) or m.size > BIGGEST:
                        raise ReleaseError(f"the package has something that does not belong: {m.name}")
                    with open(tmp / m.name, "wb") as f:
                        shutil.copyfileobj(tar.extractfile(m), f)
                        f.flush()
                        os.fsync(f.fileno())
            manifest, state = verify(tmp, self.signers), self.state
            version = manifest["version"]
            if version <= state["newest"]:
                raise ReleaseError(f"version {version} is not newer than {state['newest']}. To return to the one before: back")
            tmp.chmod(0o755)
            shutil.rmtree(self.path(version), ignore_errors=True)
            os.replace(tmp, self.path(version))
            before = state["before"] if state["trial"] else state["now"]  # one that never worked is not a way back
            self._write(now=version, before=before, trial=True, tries=0, newest=version)
        except tarfile.TarError as e:
            raise ReleaseError(f"not a package: {e}") from e
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        for old in (self.folder / "releases").iterdir():
            if old.name not in (str(version), str(before)):
                shutil.rmtree(old, ignore_errors=True)
        return version

    def back(self):
        s = self.state
        if s["before"] is None:
            raise ReleaseError("there is no release before this one")
        verify(self.path(s["before"]), self.signers)
        self._write(now=s["before"], before=None, trial=False, tries=0)
        return s["before"]

    def start(self) -> tuple[Path, dict]:
        """The release to use now. One on trial has one try: if the last start did not get to ready, back."""
        s = self.state
        if s["now"] is None:
            raise ReleaseError("no models installed")
        if s["trial"] and s["before"] is not None:
            try:
                if s["tries"]:
                    raise ReleaseError("it did not get to ready")
                manifest = verify(self.path(s["now"]), self.signers)
                self._write(tries=1)
                return self.path(s["now"]), manifest
            except ReleaseError as e:
                print(f"Models {s['now']}: {e}. Back to {s['before']}", file=sys.stderr)
                s = {"now": self.back()}
        return self.path(s["now"]), verify(self.path(s["now"]), self.signers)

    def good(self):
        if self.state["trial"]:
            self._write(trial=False, tries=0)


def pack(source, out, version, key):
    """Only models whose licence lets us sell them."""
    from .detect import DFine
    from .selftest import answer

    source, models = Path(source), []
    for m in json.loads((source / MANIFEST).read_text())["models"]:
        if m["ship"]:
            if sha256(source / m["file"]) != m["sha256"]:
                raise ReleaseError(f"{m['file']} is not the one of the list")
            models.append({k: m[k] for k in ("file", "size", "sha256", "licence")} | {"use": "objects", "classes": None, "thresholds": {}, "answer": answer(DFine(source / m["file"]))})
    if (source / "fire.json").exists():  # written by training/run.py, only for a model that was accepted
        about, file = json.loads((source / "fire.json").read_text()), source / "fire.onnx"
        if sha256(file) != about["sha256"]:
            raise ReleaseError("fire.onnx is not the one that was accepted")
        models.append({"file": file.name, "size": file.stat().st_size, "sha256": about["sha256"], "licence": about["base"], "use": "fire",
                       "classes": about["classes"], "thresholds": about["thresholds"], "answer": answer(DFine(file, names=dict(enumerate(about["classes"]))))})
    with tempfile.TemporaryDirectory() as tmp:
        manifest = Path(tmp) / MANIFEST
        manifest.write_text(json.dumps({"version": version, "models": models}, indent=1))
        subprocess.run(["ssh-keygen", "-q", "-Y", "sign", "-f", str(key), "-n", WHAT, str(manifest)], check=True)
        with tarfile.open(out, "w") as tar:
            for f in (manifest, Path(tmp) / SIGNATURE, *(source / m["file"] for m in models)):
                info = tarfile.TarInfo(f.name)  # no user, date or folder of this computer
                info.size, info.mode = f.stat().st_size, 0o644
                with open(f, "rb") as data:
                    tar.addfile(info, data)


def main(argv=None):
    p = argparse.ArgumentParser("oroneta_vision.release", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--store", default="/var/lib/oroneta-vision")
    p.add_argument("--signers", default="/etc/oroneta/models.pub")
    sub = p.add_subparsers(dest="do", required=True)
    k = sub.add_parser("pack")
    k.add_argument("out")
    k.add_argument("--version", type=int, required=True)
    k.add_argument("--key", required=True, help="private key. It never leaves the office")
    k.add_argument("--source", default=Path(__file__).resolve().parent.parent / "models")
    sub.add_parser("install").add_argument("package")
    sub.add_parser("back")
    sub.add_parser("status")
    a = p.parse_args(argv)
    try:
        if a.do == "pack":
            pack(a.source, a.out, a.version, a.key)
        elif a.do == "status":
            print(json.dumps(Store(a.store, a.signers).state))
        else:
            store = Store(a.store, a.signers)
            print(f"Models {store.install(a.package) if a.do == 'install' else store.back()} at the next start")
    except (ReleaseError, OSError, subprocess.CalledProcessError) as e:
        sys.exit(f"Error: {e}")


if __name__ == "__main__":
    main()
