"""Run one isolated Drawquarium patch using a dedicated persistent aquarium."""
import argparse
import filecmp
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PATCH = HERE / "SlowSwim"
LOCAL = Path(os.environ["LOCALAPPDATA"])
PROFILE = LOCAL / "AgentAquarium-SlowSwim"
SHIPPING = Path("Drawquarium/Binaries/Win64/Drawquarium-Win64-Shipping.exe")
HASHES = {
    "pak": "c9ab4b2dd56b76f324e08b3205f7e968bcb7e812f198546f95a5ad5c6f71626f",
    "ucas": "7bf1b0e6d6eb427a0027a7ad8c71cde84aaebd29a25012f42076f6e8b1577b16",
    "utoc": "a124c0cb3367fc84bbaf2c3032af83c972a9a37480166367e379a5f71211745f",
}
SCHOOL_HASHES = {
    "pak": "6e1e4ffc068267c095517ec8a91759c4e148db0517b03643c7b82f05c3b5950e",
    "ucas": "691fe79646b29784035057fcf17cf49cecfad7125939316e0925b6787273e38f",
    "utoc": "82f54930cbf8a636928c8a940924a53c4b6e0f7cc4f3a879adec0585c0778f67",
}


def verify(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise RuntimeError(f"Unexpected build or patch: {path.name}")


def prepare_profile(profile=PROFILE, school=False):
    destination = profile / "Saved"
    profile.mkdir(exist_ok=True)
    if destination.exists():
        return
    with tempfile.TemporaryDirectory(dir=profile) as scratch:
        source = LOCAL / "Drawquarium/Saved"
        staged = Path(scratch) / "Saved"
        if source.is_dir():
            shutil.copytree(source, staged)
            if school:
                from school_fixture import make_school
                make_school(staged)
        else:
            staged.mkdir()
        staged.rename(destination)


def skip_aquarium_patch(folder, names):
    # Only exclude the installed AgentAquarium files from the two comparison builds.
    if Path(folder) != HERE.parent / "Drawquarium/Content/Paks":
        return []
    skip = []
    for extension in ("utoc", "pak", "ucas"):
        name = "Drawquarium-Windows_0_P." + extension
        reference = HERE / "Native/AgentAquarium" / name
        if name in names and reference.is_file() and filecmp.cmp(Path(folder) / name, reference, shallow=False):
            skip.append(name)
    if skip and len(skip) != 3:
        raise RuntimeError("Incomplete AgentAquarium patch in Content/Paks")
    return skip


def play(school=False):
    profile = LOCAL / "AgentAquarium-Schooling" if school else PROFILE
    patch = HERE / "SchoolAI" if school else PATCH
    hashes = SCHOOL_HASHES if school else HASHES
    with tempfile.TemporaryDirectory(prefix=f"DQ-{patch.name}-") as temporary:
        trial = Path(temporary)
        print("Test game:", trial, flush=True)
        print("Test save:", profile / "Saved", flush=True)
        for folder in ("Drawquarium", "Engine"):
            shutil.copytree(HERE.parent / folder, trial / folder, ignore=skip_aquarium_patch)
        for name in ("Drawquarium.exe", "steam_appid.txt", "Manifest_NonUFSFiles_Win64.txt",
                     "Manifest_UFSFiles_Win64.txt"):
            shutil.copy2(HERE.parent / name, trial / name)
        exe = trial / SHIPPING
        verify(exe, "6828899e979f56168da509a81fc5b8cb37566ad551094ddd43231afa3aca159b")
        paks = trial / "Drawquarium/Content/Paks"
        verify(paks / "Drawquarium-Windows.utoc",
               "10385083272accfd7f1b9ed671683863b40e8b780843f35076107103ac41f3ff")
        verify(paks / "Drawquarium-Windows.ucas",
               "b09a9e651a23e734869162b40d1eb3a1e4595e1745295876d8ae0d071d136a3e")
        if any(paks.rglob("*_P.utoc")):
            raise RuntimeError("Use the clean portable build to run this test")
        for extension, digest in hashes.items():
            name = "Drawquarium-Windows_0_P." + extension
            shutil.copy2(patch / name, paks / name)
            verify(paks / name, digest)
        prepare_profile(profile, school)
        args = [str(exe), "-UserDir=" + str(profile) + "/", "-windowed", "-ResX=1280",
                "-ResY=720", "-nosound", "-nosplash", "-NoSteam", "-NoScreenMessages"]
        with subprocess.Popen(args, cwd=exe.parent) as process:
            print("PID:", process.pid, flush=True)
            status = process.wait()
        if status:
            raise SystemExit(status)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--school", action="store_true", help="Play the eight-fish School AI build")
    play(parser.parse_args().school)
