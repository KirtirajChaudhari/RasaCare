#!/usr/bin/env python3
"""
make_submission.py  --  Curate RasaCare source for CD/DVD submission.

Walks the Dev folder, drops build/cache/dependency junk, excludes secrets,
caps oversized binaries (so a stray model weight can't sneak in), then writes:
  - MANIFEST.txt              (full list of included files + sizes)
  - _SKIPPED_SECRETS.txt      (anything that looked like a credential)
  - _SKIPPED_TOOBIG.txt       (files over the size cap, for manual review)
  - RasaCare_Source.zip       (the thing you burn)

Run it FROM inside your Dev folder, or set ROOT below.
Windows:  python make_submission.py
"""

import os
import sys
import zipfile
from pathlib import Path

# ----------------------------------------------------------------------
# CONFIG -- adjust if needed
# ----------------------------------------------------------------------
ROOT = Path(r"D:\Engineering Masala\Sem 7\RasaCare\Dev")   # source folder
OUT_ZIP = ROOT.parent / "RasaCare_Source.zip"               # zip lands beside Dev
SIZE_CAP_MB = 25            # files larger than this are skipped + reported
INCLUDE_GIT = False         # True -> include .git history (usually not needed)
DRY_RUN = "--dry-run" in sys.argv  # survey only, do not write the zip

# Directories skipped entirely (matched by exact folder name, anywhere in tree)
SKIP_DIRS = {
    "node_modules", ".next", ".turbo", ".vercel", "out", "dist", "build",
    ".venv", "venv", "env", "__pycache__", ".pytest_cache", ".mypy_cache",
    ".ruff_cache", ".cache", "coverage", ".coverage", "logs", "tmp", "temp",
    ".idea", ".vscode", ".ipynb_checkpoints", "site-packages",
    # data / reference material -- not source code, lives on separate media
    "Dataset", "DevDataset", "Ref for review", "New folder", "~",
    ".pytest_tmp", ".graphify_chunks", "graphify-out", ".code-review-graph",
}
if not INCLUDE_GIT:
    SKIP_DIRS.add(".git")

# Files that look like secrets -> never zipped, always reported
SECRET_NAMES = {".env", ".env.local", ".env.production", ".env.development"}
SECRET_SUFFIXES = {".pem", ".key", ".crt", ".p12", ".pfx"}
SECRET_HINTS = ("credential", "service-account", "serviceaccount", "secret")

# Big binary types that are usually data/model artifacts, not "source".
# These get the size cap applied; small ones still pass through.
HEAVY_SUFFIXES = {
    ".gguf", ".bin", ".safetensors", ".pt", ".pth", ".onnx", ".ckpt",
    ".parquet", ".db", ".sqlite", ".sqlite3", ".zip", ".tar", ".gz", ".7z",
    ".mp4", ".mov", ".psd", ".pdf",
}

CAP_BYTES = SIZE_CAP_MB * 1024 * 1024


def is_secret(p: Path) -> bool:
    n = p.name.lower()
    # .env.example / .env.sample are template files, not secrets
    if n in {".env.example", ".env.sample", ".env.template"}:
        return False
    if p.name in SECRET_NAMES:
        return True
    if n.startswith(".env."):
        return True
    if p.suffix.lower() in SECRET_SUFFIXES:
        return True
    return any(h in n for h in SECRET_HINTS)


def main():
    if not ROOT.exists():
        raise SystemExit(f"ROOT not found: {ROOT}")

    included, secrets, toobig = [], [], []

    for dirpath, dirnames, filenames in os.walk(ROOT):
        # prune skip-dirs in place so os.walk doesn't descend into them
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            fp = Path(dirpath) / fn
            try:
                size = fp.stat().st_size
            except OSError:
                continue

            if is_secret(fp):
                secrets.append((fp, size))
                continue

            if fp.suffix.lower() in HEAVY_SUFFIXES and size > CAP_BYTES:
                toobig.append((fp, size))
                continue

            if size > CAP_BYTES * 4:   # absolute backstop for any huge file
                toobig.append((fp, size))
                continue

            included.append((fp, size))

    included.sort(key=lambda x: str(x[0]).lower())
    total = sum(s for _, s in included)

    # ---- write reports ----
    def rel(p): return p.relative_to(ROOT).as_posix()

    (ROOT.parent / "MANIFEST.txt").write_text(
        "RasaCare source submission - included files\n"
        f"Total: {len(included)} files, {total/1e6:.1f} MB\n\n"
        + "\n".join(f"{s:>10,d}  {rel(p)}" for p, s in included),
        encoding="utf-8",
    )
    (ROOT.parent / "_SKIPPED_SECRETS.txt").write_text(
        "Excluded as possible credentials (verify before sharing the folder):\n\n"
        + "\n".join(rel(p) for p, _ in secrets), encoding="utf-8",
    )
    (ROOT.parent / "_SKIPPED_TOOBIG.txt").write_text(
        f"Skipped: larger than {SIZE_CAP_MB} MB cap. Add manually if a viva needs them:\n\n"
        + "\n".join(f"{s/1e6:>8.1f} MB  {rel(p)}" for p, s in sorted(toobig, key=lambda x: -x[1])),
        encoding="utf-8",
    )

    # ---- build zip ----
    if not DRY_RUN:
        with zipfile.ZipFile(OUT_ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for p, _ in included:
                z.write(p, arcname=Path("RasaCare") / rel(p))
        zsize = OUT_ZIP.stat().st_size
    else:
        zsize = 0

    # ---- summary ----
    print("=" * 60)
    print(f"Included : {len(included):>6} files  ({total/1e6:.1f} MB raw)")
    if DRY_RUN:
        print("Zip      : (dry-run, no zip written)")
    else:
        print(f"Zip      : {OUT_ZIP}  ({zsize/1e6:.1f} MB)")
    print(f"Secrets  : {len(secrets):>6} skipped  -> _SKIPPED_SECRETS.txt")
    print(f"Too big  : {len(toobig):>6} skipped  -> _SKIPPED_TOOBIG.txt")
    print("=" * 60)
    if not DRY_RUN:
        fit = "CD (700 MB)" if zsize < 700e6 else "DVD (4.7 GB)" if zsize < 4.7e9 else "USB only"
        print(f"Fits on  : {fit}")
    if toobig:
        print("\nLargest skipped (review if needed):")
        for p, s in sorted(toobig, key=lambda x: -x[1])[:8]:
            print(f"  {s/1e6:8.1f} MB  {rel(p)}")


if __name__ == "__main__":
    main()
