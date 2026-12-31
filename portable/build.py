"""Build into a new directory. The video is optional at build time."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MOVIE = "引月开场动画.mp4"
MOVIE_SHA = "e7ebfc61d3c848a95b78858023e86169619ab6742d782c750e481298d4ed525c"


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def compile_intro(folder, work, source):
    fx = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319"
    code = work / "Intro.cs"
    assert source.count("@CORE_SHA256@") == 1
    code.write_text(source.replace("@CORE_SHA256@", digest(folder / "TurnKit.exe").upper()), "utf8")
    exe = folder / "TurnKit-引月.exe"
    subprocess.run([fx / "csc.exe", "/nologo", "/target:winexe", "/platform:x64",
                    "/codepage:65001", "/optimize+", "/debug-", "/out:" + str(exe),
                    "/win32icon:" + str(ROOT / "turnkit.ico"),
                    *["/reference:" + str(fx / name) for name in
                      ("WPF/PresentationCore.dll", "WPF/PresentationFramework.dll",
                       "WPF/WindowsBase.dll", "System.Xaml.dll")], code], check=True)
    return exe


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path, help="new portable folder")
    parser.add_argument("--movie", type=Path, help="original Yinyue MP4 from the release")
    args = parser.parse_args()
    if args.movie and digest(args.movie) != MOVIE_SHA:
        parser.error("MP4 does not match the original Yinyue film")
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    work = Path(tempfile.mkdtemp(prefix="turnkit-build-"))
    os.environ.update(PYINSTALLER_CONFIG_DIR=str(work / "cache"), CODEX_HOME=str(work / "home"),
                      PYTHONDONTWRITEBYTECODE="1")
    (work / "home").mkdir()
    subprocess.run([sys.executable, "-B", "-m", "PyInstaller", "--log-level", "ERROR",
                    "--specpath", work, "--workpath", work / "build", "--distpath", folder,
                    "--onefile", "--windowed", "--name", "TurnKit", "--icon", ROOT / "turnkit.ico",
                    "--add-data", str(ROOT / "turnkit.js")+";.", "--add-data", str(ROOT / "turnkit.ico")+";.",
                    "--add-data", str(ROOT / "pywin32-LICENSE.txt")+";.", "start.py"], cwd=ROOT, check=True)
    core = folder / "TurnKit.exe"
    subprocess.run([core, "--selftest"], cwd=work, check=True, timeout=60)
    compile_intro(folder, work, (HERE / "Intro.cs").read_text("utf8"))
    for path in (ROOT / "LICENSE", ROOT / "pywin32-LICENSE.txt", HERE / "使用说明.txt"):
        shutil.copyfile(path, folder / path.name)
    if args.movie:
        shutil.copyfile(args.movie, folder / MOVIE)
    for file in sorted(folder.iterdir()):
        print(digest(file), file.name)


if __name__ == "__main__":
    main()
