"""Install a locally rebuilt Vite game without deleting previous assets/data."""
from pathlib import Path
import shutil
root = Path(__file__).resolve().parents[1]
src = root / "game-ui" / "dist"
dst = root / "web" / "game"
if not (src / "index.html").is_file() or not (src / "assets").is_dir():
    raise SystemExit("Run npm run build in game-ui first.")
dst.mkdir(parents=True, exist_ok=True)
if (dst / "index.html").exists() and not (dst / "index-before-local-build.html").exists():
    shutil.copy2(dst / "index.html", dst / "index-before-local-build.html")
shutil.copytree(src / "assets", dst / "assets", dirs_exist_ok=True)
if (src / "real").is_dir():
    shutil.copytree(src / "real", dst / "real", dirs_exist_ok=True)
html=(src / "index.html").read_text(encoding="utf-8")
# The browser starts fetching the building and the agents before the page has even started.
for name in ("factory-world", "studio-workers"):
    found = next((src / "assets").glob(f"{name}-*.glb"), None)
    if found:
        html = html.replace("</head>", f'<link rel="preload" as="fetch" crossorigin href="./assets/{found.name}"/></head>')
font = next((src / "assets").glob("mona-sans-latin-standard-normal-*.woff2"), None)
if font:
    html = html.replace("</head>", f'<link rel="preload" as="font" type="font/woff2" crossorigin href="./assets/{font.name}"/></head>')
(dst / "index.html").write_text(html.replace("./assets/","/game-assets/assets/"),encoding="utf-8")
print("Game built and installed. Local data and past asset files retained.")
