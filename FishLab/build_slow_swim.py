"""Build an optional slow-swimming patch for Drawquarium Win64, Steam 27341318."""
import hashlib
import json
import os
import re
import struct
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAME = HERE.parent / "Drawquarium"
TOOLS = Path(os.environ.get("DQ_TOOLS", HERE.parent / "tools"))
RETOC = TOOLS / "retoc.exe"
REPAK = TOOLS / "repak.exe"
TOC = GAME / "Content/Paks/Drawquarium-Windows.utoc"
FISH_PATH = "../../../Drawquarium/Content/Blueprints/Fish/BP_Fish.uasset"
PATCH_NAME = "Drawquarium-Windows_0_P"
FISH_HASH = "5da8c9c14d85a92e0b06a9aca3dafd2213f2a07b3f4525ce3b22bd86c1107e63"
SHIPPING_HASH = "6828899e979f56168da509a81fc5b8cb37566ad551094ddd43231afa3aca159b"
TOC_HASH = "10385083272accfd7f1b9ed671683863b40e8b780843f35076107103ac41f3ff"


def check_file(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Unsupported build: {path.name}")


def read_fish(toc):
    rows = subprocess.check_output([RETOC, "list", toc, "--path", "--store"], text=True)
    row, = [line for line in rows.splitlines() if f" {FISH_PATH} " in line.split('"')[0]]
    chunk_id = row.split()[1]
    if not chunk_id.endswith("00000001") or "shader_map_hashes: []" not in row:
        raise ValueError("Unexpected fish package layout")
    imports = [int(value) for value in re.findall(r"FPackageId\((\d+)\)", row)]
    if len(imports) != 39:
        raise ValueError("Unexpected fish dependency count")
    data = subprocess.check_output([RETOC, "get", toc, chunk_id])
    return chunk_id, imports, data


def modify_speed(package):
    if hashlib.sha256(package).hexdigest() != FISH_HASH:
        raise ValueError("BP_Fish differs from the inspected version")
    # UE 5.6 Zen package. Select Update Level export 153, then verify the
    # assignment and its use in Swim Movement before changing the constant.
    header_size = struct.unpack_from("<I", package, 4)[0]
    exports = struct.unpack_from("<I", package, 32)[0]

    def function(index, expected_name, expected_size):
        offset, size, name = struct.unpack_from("<QQI", package, exports + index * 72)
        if (name, size) != (expected_name, expected_size):
            raise ValueError(f"Export mismatch at {index}")
        return header_size + offset

    update = function(153, 762, 4433) + 1508
    swim = function(114, 660, 18856) + 8226
    field = struct.pack("<4I", 1, 611, 0, 1)  # Scale Speed Multiplier
    assignment = b"\x0f" + field + b"\x01" + field + b"\x37"
    if package[update + 1120:update + 1155] != assignment:
        raise ValueError("Missing EX_Let for the speed multiplier")
    multiply = struct.pack("<BiB", 0x68, -139, 1) + field
    if not package.startswith(multiply, swim + 7682):
        raise ValueError("Swim Movement no longer reads the same field")
    offset = update + 1155
    if struct.unpack_from("<d", package, offset)[0] != 2.0:
        raise ValueError("Unexpected multiplier")
    print(f"Update Level: Scale Speed Multiplier 2.0 -> 0.2 at package byte {offset}")
    return package[:offset] + struct.pack("<d", 0.2) + package[offset + 8:]


def container_header(container_id, package_id, dependencies):
    # One store entry. Its first relative view points past the 16-byte
    # entry to the original imported package IDs, the shader view is empty.
    store = struct.pack("<IIII", len(dependencies), 16, 0, 0)
    store += b"".join(struct.pack("<Q", value) for value in dependencies)
    header = struct.pack("<4sI8sI8sI", b"nCoI", 5, container_id, 1, package_id, len(store))
    header += store + bytes(20)  # optional segments, names, localization, redirects
    return header + struct.pack("<QQI", len(header) + 16, 4, 0)


def build(modify=modify_speed, destination=HERE / "SlowSwim", marker_name="SlowSwim",
          description="Drawquarium 27341318 - Slow Swim 0.2"):
    check_file(GAME / "Binaries/Win64/Drawquarium-Win64-Shipping.exe", SHIPPING_HASH)
    check_file(TOC, TOC_HASH)
    chunk_id, dependencies, original = read_fish(TOC)
    patched = modify(original)
    with tempfile.TemporaryDirectory(dir=HERE) as work:
        root = Path(work)
        output = root / "ready"
        output.mkdir()
        raw = root / "raw"
        chunks = raw / "chunks"
        chunks.mkdir(parents=True)
        (chunks / chunk_id).write_bytes(patched)
        manifest = {"chunk_paths": {chunk_id: FISH_PATH}, "mount_point": "../../../",
                    "version": "ReplaceIoChunkHashWithIoHash"}
        (raw / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        toc = output / (PATCH_NAME + ".utoc")
        # retoc derives the container ID from the case-sensitive basename.
        probe = root / toc.name
        subprocess.run([RETOC, "pack-raw", raw, probe], check=True)
        container_id = probe.read_bytes()[56:64]
        header = container_header(container_id, bytes.fromhex(chunk_id)[:8], dependencies)
        (chunks / (container_id.hex() + "00000006")).write_bytes(header)
        subprocess.run([RETOC, "pack-raw", raw, toc], check=True)
        subprocess.run([RETOC, "verify", toc], check=True)
        if read_fish(toc) != (chunk_id, dependencies, patched):
            raise ValueError("Patch read-back differs")

        marker = root / "marker/Drawquarium/Content"
        marker.mkdir(parents=True)
        (marker / (marker_name + ".txt")).write_text(description, encoding="ascii")
        pak = toc.with_suffix(".pak")
        subprocess.run([REPAK, "pack", "--version", "V11", root / "marker", pak], check=True)
        subprocess.run([REPAK, "info", pak], check=True)
        if destination.exists():
            if not destination.is_dir() or set(p.name for p in destination.iterdir()) != set(p.name for p in output.iterdir()):
                raise FileExistsError(destination)
            for path in output.iterdir():
                check_file(destination / path.name, hashlib.sha256(path.read_bytes()).hexdigest())
        else:
            output.rename(destination)
    print("Verified:", destination)


if __name__ == "__main__":
    build()
