"""Zero-dependency downloader, SHA256 verifier, and merger for ZZZ Desktop Pets GGUF models."""
from __future__ import annotations

import argparse
import hashlib
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_REPO = "yuluo-zero/zzz-desktop-pets-llm"
DEFAULT_TAG = "v1.0.0"
CHUNK_SIZE = 8 * 1024 * 1024

MANIFEST: dict[str, dict] = {
    "dracaene": {
        "filename": "my-dracaene-q6_k.gguf",
        "size": 3563032960,
        "sha256": "ab0e57d9399b44757056ba9450d96c1d75747a1b9c2e8efa90604ee7894e04c3",
        "parts": [
            {
                "filename": "my-dracaene-q6_k.gguf.part01",
                "size": 1781516480,
                "sha256": "3351a0b19896b9da8349f33f014520b59f0c661e551325b49dbb26f2dd4e1c7a",
            },
            {
                "filename": "my-dracaene-q6_k.gguf.part02",
                "size": 1781516480,
                "sha256": "8cd6fba805345f3217ad4a61e29bcda204ca9e114a0f0880d279916f40da6e22",
            },
        ],
    },
    "fairy": {
        "filename": "my-fairy-q6_k.gguf",
        "size": 3563032960,
        "sha256": "8675a869b6a009318cba2a2905e487a964035c443f9f6533c1f6c214885203ca",
        "parts": [
            {
                "filename": "my-fairy-q6_k.gguf.part01",
                "size": 1781516480,
                "sha256": "a7c6b0432cf82ee568e73076908b0342867f75af297fe106adb399aa5040435b",
            },
            {
                "filename": "my-fairy-q6_k.gguf.part02",
                "size": 1781516480,
                "sha256": "f4d688f2a0009e04a6da164c79e7b4f1f6640b30d4cb019fc0e02d7de4fe3234",
            },
        ],
    },
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            buf = f.read(CHUNK_SIZE)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def fmt_gb(n: int) -> str:
    return f"{n / (1024 ** 3):.2f} GiB"


def download_part(url: str, dest: Path, expected_size: int, expected_sha: str, retries: int = 3) -> None:
    if dest.exists() and dest.stat().st_size == expected_size:
        print(f"  [SKIP] {dest.name} exists, verifying SHA256 ...", flush=True)
        if sha256_file(dest) == expected_sha:
            print(f"  [OK]   {dest.name}", flush=True)
            return
        print(f"  [WARN] {dest.name} checksum mismatch, re-downloading ...", flush=True)
        dest.unlink(missing_ok=True)

    tmp = dest.with_suffix(dest.suffix + ".tmp")
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "zzz-desktop-pets-downloader/1.0"})
            with urllib.request.urlopen(req, timeout=60) as resp, tmp.open("wb") as out:
                h = hashlib.sha256()
                done = 0
                last_pct = -1
                while True:
                    chunk = resp.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    out.write(chunk)
                    h.update(chunk)
                    done += len(chunk)
                    pct = int(done * 100 / expected_size)
                    if pct >= last_pct + 5 or done == expected_size:
                        print(f"\r  [DL]   {dest.name}: {pct:3d}% ({fmt_gb(done)} / {fmt_gb(expected_size)})", end="", flush=True)
                        last_pct = pct
                print(flush=True)
            got = h.hexdigest()
            if done != expected_size or got != expected_sha:
                raise ValueError(f"Integrity check failed (size={done}/{expected_size}, sha={got[:12]}...)")
            os.replace(tmp, dest)
            print(f"  [OK]   {dest.name} verified", flush=True)
            return
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            tmp.unlink(missing_ok=True)
            print(f"\n  [RETRY {attempt}/{retries}] {dest.name}: {exc}", flush=True)
            if attempt == retries:
                raise
            time.sleep(5 * attempt)


def merge_and_verify(out_dir: Path, spec: dict, keep_parts: bool) -> Path:
    final_path = out_dir / spec["filename"]
    tmp_path = out_dir / (spec["filename"] + ".tmp")
    print(f"  [MERGE] -> {final_path.name} ...", flush=True)
    h = hashlib.sha256()
    total = 0
    with tmp_path.open("wb") as out:
        for part in spec["parts"]:
            pp = out_dir / part["filename"]
            with pp.open("rb") as inp:
                while True:
                    buf = inp.read(CHUNK_SIZE)
                    if not buf:
                        break
                    out.write(buf)
                    h.update(buf)
                    total += len(buf)
    got = h.hexdigest()
    if total != spec["size"] or got != spec["sha256"]:
        tmp_path.unlink(missing_ok=True)
        raise RuntimeError(f"Merged file failed check: size={total}/{spec['size']}, sha={got}")
    os.replace(tmp_path, final_path)
    print(f"  [DONE] {final_path} ({fmt_gb(total)}, SHA256 OK)", flush=True)
    if not keep_parts:
        for part in spec["parts"]:
            (out_dir / part["filename"]).unlink(missing_ok=True)
    return final_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Download, verify, and merge Dracaene & Fairy GGUF models.")
    parser.add_argument("--repo", default=DEFAULT_REPO, help="GitHub repo (owner/name).")
    parser.add_argument("--tag", default=DEFAULT_TAG, help="Release tag.")
    parser.add_argument("--model", choices=("all", "dracaene", "fairy"), default="all", help="Which model(s) to fetch.")
    parser.add_argument("--out-dir", default="models", help="Destination directory for merged .gguf files.")
    parser.add_argument("--mirror", default="", help="Optional URL prefix mirror, e.g. https://ghproxy.net/")
    parser.add_argument("--keep-parts", action="store_true", help="Keep .part01/.part02 files after merge.")
    parser.add_argument("--verify-only", action="store_true", help="Only verify already-merged .gguf files locally.")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    if not args.verify_only:
        out_dir.mkdir(parents=True, exist_ok=True)

    keys = ("dracaene", "fairy") if args.model == "all" else (args.model,)
    base_url = f"https://github.com/{args.repo}/releases/download/{args.tag}/"
    if args.mirror:
        base_url = args.mirror.rstrip("/") + "/" + base_url

    all_ok = True
    for key in keys:
        spec = MANIFEST[key]
        final_path = out_dir / spec["filename"]
        print(f"\n=== {key} ({spec['filename']}, {fmt_gb(spec['size'])}) ===", flush=True)
        if final_path.exists() and final_path.stat().st_size == spec["size"]:
            print(f"  [CHECK] Verifying existing {final_path.name} ...", flush=True)
            if sha256_file(final_path) == spec["sha256"]:
                print(f"  [OK]    {final_path.name} matches SHA256.", flush=True)
                continue
            if args.verify_only:
                print(f"  [FAIL]  {final_path.name} SHA256 mismatch!", flush=True)
                all_ok = False
                continue
            print(f"  [WARN]  {final_path.name} corrupted; re-downloading.", flush=True)
        elif args.verify_only:
            print(f"  [MISS]  {final_path} not found.", flush=True)
            all_ok = False
            continue

        for part in spec["parts"]:
            download_part(base_url + part["filename"], out_dir / part["filename"], part["size"], part["sha256"])
        merge_and_verify(out_dir, spec, keep_parts=args.keep_parts)

    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
