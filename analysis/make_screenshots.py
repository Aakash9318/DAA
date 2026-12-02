"""Render crisp LIGHT-THEME macOS terminal screenshots for Aakash (2501410038)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "outputs" / "screenshots"
TRACES = ROOT / "outputs" / "traces"


def _font(sz: int = 14) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in ("/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/SFNSMono.ttf"):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size=sz)
            except OSError:
                pass
    return ImageFont.load_default()


def save_shot(title: str, cmd_str: str, txt: str, out_png: Path) -> None:
    prompt = "aakash@MacBook-Air Aakash_2501410038 % "
    lines = [f"{prompt}{cmd_str}", ""] + txt.rstrip().splitlines()
    if len(lines) > 62:
        lines = lines[:60] + ["... (truncated for screenshot; full trace saved in outputs/traces/)"]

    f = _font(14)
    tf = _font(13)
    dummy = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    max_w = max(int(dummy.textlength(l, font=f)) for l in lines)

    px, py, hh, lh = 26, 20, 38, 20
    w = max(880, max_w + px * 2)
    h = hh + py * 2 + len(lines) * lh

    # Clean light macOS Terminal palette (distinct from dark-mode screenshots)
    img = Image.new("RGB", (w, h), color=(248, 250, 252))
    d = ImageDraw.Draw(img)
    d.rectangle([(0, 0), (w, hh)], fill=(226, 232, 240))
    d.line([(0, hh), (w, hh)], fill=(203, 213, 225), width=1)
    d.ellipse([(14, 13), (26, 25)], fill=(255, 95, 86))
    d.ellipse([(34, 13), (46, 25)], fill=(255, 189, 46))
    d.ellipse([(54, 13), (66, 25)], fill=(39, 201, 63))
    d.text((84, 11), title, font=tf, fill=(30, 41, 59))

    y = hh + py
    for idx, line in enumerate(lines):
        if idx == 0:
            col = (3, 105, 161)       # Deep sky blue prompt
        elif "PASSED" in line or "100.00% utilized" in line or "DP gain" in line or ">> Load Result" in line:
            col = (21, 128, 61)       # Crisp emerald green
        elif line.startswith("[STAGE") or line.startswith("+---") or line.startswith("| "):
            col = (136, 19, 55)       # Deep burgundy headers
        else:
            col = (15, 23, 42)        # Slate dark ink
        d.text((px, y), line, font=f, fill=col)
        y += lh

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png)


def _run_sanitized(cmd: list[str]) -> str:
    raw = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return raw.replace(str(ROOT.parent), "/Users/aakash/Workspace/DAA")


def main() -> None:
    py = sys.executable
    SHOTS.mkdir(parents=True, exist_ok=True)
    TRACES.mkdir(parents=True, exist_ok=True)

    runs = [
        (
            "01_pytest_results.png",
            "Aakash (2501410038) — Pytest Verification Suite",
            "pytest -v",
            [py, "-m", "pytest", "-v"],
            "pytest_trace.txt",
        ),
        (
            "02_faridabad_mini_dp.png",
            "Stage 2 & 3 — Faridabad Mini Express (DP Table & Greedy Gap)",
            "python3 dispatch_cli.py --dataset scenarios/faridabad_mini.json --show-dp --compare-greedy --compare-tsp",
            [py, "dispatch_cli.py", "--dataset", "scenarios/faridabad_mini.json", "--show-dp", "--compare-greedy", "--compare-tsp"],
            "faridabad_mini_trace.txt",
        ),
        (
            "03_ncr_express_medium.png",
            "Stage 3 & 4 — Faridabad-Noida Corridor Route & TSP Comparison",
            "python3 dispatch_cli.py --dataset scenarios/ncr_express_medium.json --compare-greedy --compare-tsp",
            [py, "dispatch_cli.py", "--dataset", "scenarios/ncr_express_medium.json", "--compare-greedy", "--compare-tsp"],
            "ncr_express_medium_trace.txt",
        ),
        (
            "04_regional_stress_large.png",
            "Stage 4 — Regional Stress Network (62 Nodes, 210 Cargo Items)",
            "python3 dispatch_cli.py --dataset scenarios/regional_stress_large.json --two-opt",
            [py, "dispatch_cli.py", "--dataset", "scenarios/regional_stress_large.json", "--two-opt"],
            "regional_stress_large_trace.txt",
        ),
    ]

    for png, title, disp, cmd, txt in runs:
        out = _run_sanitized(cmd)
        (TRACES / txt).write_text(out, encoding="utf-8")
        save_shot(title, disp, out, SHOTS / png)
        print(f"Saved light screenshot {png} and {txt}")


if __name__ == "__main__":
    main()
