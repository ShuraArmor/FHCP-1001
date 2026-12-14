"""Check paired-study inputs locally and optionally audit external build sources."""
from hashlib import sha256
from pathlib import Path

# Pin the original list, including the hashes of files no longer in the tree.
MANIFEST_SHA256 = "f4971b714bdbc139260c2db59a4b7ac2417d3abfa9e2e4ee71357f58e3c82f63"


def verify_manifest(evidence: Path, archive: Path | None = None):
    manifest = (evidence / "priority/frozen.sha256").read_bytes()
    if sha256(manifest).hexdigest() != MANIFEST_SHA256:
        raise ValueError("Unexpected paired-study manifest")

    inputs = sources = 0
    binary = False
    for line in manifest.decode("ascii").splitlines():
        expected, name = line.split()
        if name == "priority/trial.exe":
            if archive is None or not (archive / "evidence" / name).exists():
                continue
            binary = True
            path = archive / "evidence" / name
        elif name.startswith("mechanism/") or name in ("priority/prepare.py", "priority/run.ps1"):
            # The archived prepare.py also generated native build manifests.
            # Today's data-only helper is checked through the reconstructed inputs.
            if archive is None:
                continue
            sources += 1
            path = archive / "evidence" / name
        else:
            inputs += 1
            path = evidence / name
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Frozen file mismatch: {path}")

    print(f"Verified {inputs} frozen study inputs.")
    if archive is None:
        print("External sources not checked. Supply --archive to audit them.")
    else:
        print(f"Verified {sources} archived source and build files.")
    print("Original executable verified." if binary else "Original executable not checked.")
