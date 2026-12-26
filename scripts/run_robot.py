"""Capture console without ever echoing an unsanitized subprocess stream."""
from pathlib import Path
import subprocess
import sys


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "console.txt").open("w", encoding="utf-8") as console:
        result = subprocess.run([sys.executable, "-m", "robot", "--outputdir", str(directory),
                                 *sys.argv[2:]], stdout=console, stderr=subprocess.STDOUT,
                                text=True)
    print(f"Robot exit code: {result.returncode}. Console captured for security verification.")
    sys.exit(result.returncode)
