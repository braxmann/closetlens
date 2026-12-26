"""Prepare local frames and disjoint frame lists for the ExAvatar Custom dataset."""
import argparse
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path, help="New ExAvatar subject directory")
    args = parser.parse_args()
    if args.output.exists() or not args.video.is_file():
        parser.error("Provide an existing video and a new subject directory")
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        subject = Path(temp) / "subject"
        frames = subject / "frames"
        frames.mkdir(parents=True)
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(args.video), "-vf", "fps=5", "-start_number", "0",
                        str(frames / "%d.png")], check=True)
        ids = sorted(int(p.stem) for p in frames.glob("*.png"))
        if len(ids) < 10:
            parser.error("At least ten frames are required for separate training and test lists")
        # A continuous held-out segment avoids placing a test frame between two near-identical training frames.
        boundary = len(ids) - max(2, len(ids) // 5)
        for name, selected in {"train": ids[:boundary], "test": ids[boundary:], "all": ids}.items():
            (subject / f"frame_list_{name}.txt").write_text("".join(f"{i}\n" for i in selected))
        shutil.move(subject, args.output)


if __name__ == "__main__":
    main()
