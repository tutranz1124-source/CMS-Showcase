"""Compose the ordered CSS sources into the single committed runtime stylesheet."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "styles"
OUTPUT = ROOT / "styles.css"
PARTS = (
    "01-foundation.css",
    "02-editorial-foundation.css",
    "03-brand-and-imagery.css",
    "04-editorial-refinements.css",
    "05-public-chapters.css",
    "06-motion-and-workspace.css",
    "07-media.css",
    "08-content-editor.css",
    "09-business-workspace.css",
    "10-accessibility-and-demo.css",
)


def compose(source_dir: Path = SOURCE_DIR) -> bytes:
    # Explicit order is part of the design contract; don't sort by selector or
    # move media queries across sections. Preserve bytes including whitespace.
    actual = {p.name for p in source_dir.glob("*.css")}
    if actual != set(PARTS):
        raise ValueError("Unexpected or missing CSS source sections")
    return b"".join((source_dir / name).read_bytes() for name in PARTS)


def check(output: Path = OUTPUT, source_dir: Path = SOURCE_DIR):
    expected = compose(source_dir)
    if not output.is_file() or output.read_bytes() != expected:
        raise ValueError("styles.css is stale; run python scripts/build_styles.py")
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate the committed bundle without writing")
    args = parser.parse_args()
    try:
        if args.check:
            data = check()
            print(f"CSS bundle synchronized: {len(data)} bytes")
        else:
            data = compose()
            OUTPUT.write_bytes(data)
            print(f"CSS bundle generated: {len(data)} bytes")
    except (OSError, ValueError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
