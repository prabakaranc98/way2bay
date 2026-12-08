"""Record the discovery replay page as an animated GIF for the README (optional; needs Playwright, Google Chrome, ffmpeg).

    .venv/bin/python lab/evals/replay_gif.py --task disc-p0-way_home      # needs `make server` running on :8780

Loads site/discovery/ once, steps through every frame, screenshots the request, both maps and the legend, and joins the
frames with ffmpeg (1.6 s a step, the picks held longer) into docs/figures/discovery_replay.gif.
"""
from __future__ import annotations

import argparse
import asyncio
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


async def frames(url, outdir, card=None):
    """Every step as a frame of one fixed height (the tallest, the picks with the judges); and a 2x share card of the picks."""
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True, args=["--ignore-gpu-blocklist", "--enable-gpu"])
        for scale in ((1, 2) if card else (1,)):
            pg = await b.new_page(viewport={"width": 1180, "height": 1000}, device_scale_factor=scale)
            await pg.goto(url, wait_until="domcontentloaded")
            await pg.wait_for_function("document.querySelector('#P0 .cap') && document.querySelector('#P0 .cap').innerText.length > 5", timeout=30000)
            await pg.wait_for_timeout(5000)
            n = await pg.evaluate("maxStep()")
            await pg.evaluate(f"S.step = {n}; render(false)")
            await pg.wait_for_timeout(1200)
            h = await pg.evaluate("document.querySelector('.legend').getBoundingClientRect().bottom + 14")
            if scale == 2:
                await pg.wait_for_timeout(1500)
                await pg.screenshot(path=str(card), full_page=True, clip={"x": 0, "y": 0, "width": 1180, "height": h})
                await pg.close()
                continue
            for k in range(n + 1):
                await pg.evaluate(f"S.step = {k}; render(false)")
                await pg.wait_for_timeout(1800)
                await pg.screenshot(path=str(outdir / f"f{k:02d}.png"), full_page=True, clip={"x": 0, "y": 0, "width": 1180, "height": h})
            await pg.close()
        await b.close()
        return n + 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", default="disc-p0-way_home")
    ap.add_argument("--model", default="qwen_qwen4-35b-a3b")
    ap.add_argument("--left", default="discover-program")
    ap.add_argument("--right", default="discover-loop")
    ap.add_argument("--base", default="http://127.0.0.1:8780/site/discovery/")
    ap.add_argument("--out", default=None, help="default: docs/figures/discovery_replay.gif for the way home, else docs/figures/replay/<task>.gif")
    a = ap.parse_args()
    pair_ = "" if (a.left, a.right) == ("discover-program", "discover-loop") else f"-{a.left.replace('discover-', '')}-vs-{a.right.replace('discover-', '')}"
    a.out = a.out or str(ROOT / "docs" / "figures" / ("discovery_replay.gif" if a.task == "disc-p0-way_home" and not pair_ else f"replay/{a.task.replace('disc-', '')}{pair_}.gif"))
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        pair = "" if (a.left, a.right) == ("discover-program", "discover-loop") else f"-{a.left.replace('discover-', '')}-vs-{a.right.replace('discover-', '')}"
        card = ROOT / "docs" / "figures" / "replay" / f"{a.task.replace('disc-', '')}{pair}.png"
        card.parent.mkdir(parents=True, exist_ok=True)
        n = asyncio.run(asyncio.wait_for(frames(f"{a.base}?capture=1&task={a.task}&model={a.model}&left={a.left}&right={a.right}", d, card), 240))
        lst = d / "list.txt"
        lines = [f"file '{d / f'f{k:02d}.png'}'\nduration {3.6 if k == n - 1 else 1.6}" for k in range(n)]
        lst.write_text("\n".join(lines) + f"\nfile '{d / f'f{n - 1:02d}.png'}'\n")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf",
                        "scale=880:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=160:stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=4",
                        "-loop", "0", a.out], check=True)
    print(f"{a.out}: {n} frames, {Path(a.out).stat().st_size // 1024} kB · share card {card.relative_to(ROOT)}: {card.stat().st_size // 1024} kB")


if __name__ == "__main__":
    main()
