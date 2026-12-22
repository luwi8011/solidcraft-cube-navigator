"""Build dist/install-cube-navigator.cmd: scripts/install.cmd with the settings profile inside it.

Run after make_cube.py. Standard library only.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
profile = (ROOT / "dist/cube-navigator.solidcraft-profile.json").read_text().strip()
script = (ROOT / "scripts/install.cmd").read_text().replace("@@PROFILE@@", profile)
# cmd.exe needs CRLF line ends, and reads the file in the system code page: ASCII only.
(ROOT / "dist/install-cube-navigator.cmd").write_bytes(script.replace("\n", "\r\n").encode("ascii"))
