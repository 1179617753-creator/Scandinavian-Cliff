"""Regenerate only the synthetic 4x1 RGBA test sample; don't overwrite other files."""
from pathlib import Path
import base64
base=Path(__file__).resolve().parent.parent/"assets"
src=base/"rgba-mask-fixture.png.base64"
dst=base/"rgba-mask-fixture.png"
data=base64.b64decode(src.read_text().strip(),validate=True)
if dst.exists() and dst.read_bytes()!=data:
    raise SystemExit("Refusing to overwrite changed fixture")
dst.write_bytes(data)
print("Synthetic fixture:",dst)
