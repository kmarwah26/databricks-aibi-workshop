"""Render images/*.svg to images/*.png (2x) using headless Google Chrome."""
import glob
import os
import re
import subprocess
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

for svg in sorted(glob.glob(os.path.join(ROOT, "images", "*.svg"))):
    content = open(svg).read()
    w, h = map(int, re.search(r'width="(\d+)" height="(\d+)"', content).groups())
    html = f'<html><body style="margin:0;background:#F9F7F4">{content}</body></html>'
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(html)
    png = svg[:-4] + ".png"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={w},{h}",
                    "--force-device-scale-factor=2", f"--screenshot={png}", f"file://{f.name}"],
                   check=True, capture_output=True)
    os.unlink(f.name)
    print("rendered", os.path.basename(png))
