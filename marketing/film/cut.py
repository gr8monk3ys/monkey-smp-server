"""Cuts the trailer from the takes run.sh films: 1920 x 1080, 60 frames a second, a cut on a beat, a line of words a
shot.

    python3 marketing/film/cut.py <folder of takes> <music.wav or -> <out.mp4>

Every picture is the game's own. The first line and the last card say so, and that the players are stand-ins. Needs
ffmpeg, Pillow, fonttools and brotli (for the site's font).
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "art"))
from cards import CREAM, GOLD, INK, NIGHT, RED, bungee, logo  # noqa: E402

W, H, FPS = 1920, 1080, 60
SMALL = HERE.parents[1] / "site/public/fonts/atkinson-next-latin.woff2"
HONEST = "Filmed in Minecraft on the Season 1 server build, before launch. Players are stand-ins."

# take, seconds in, seconds long, then words: (from, to, [(line, colour)], where)
SHOTS = [
    ("1-arrive", 0.0, 6.0, [(0.6, 5.7, [("A NEW MINECRAFT SERVER", CREAM)], "low")]),
    ("2-plaza", 0.0, 4.0, [(0.2, 3.8, [("EVERYONE STARTS WITH", CREAM), ("10 HEARTS AND $0", GOLD)], "low")]),
    ("3-dig", 0.0, 4.0, [(0.2, 3.8, [("DIG SOMETHING UP.", CREAM)], "top")]),
    ("4-shop", 0.0, 3.5, [(0.2, 3.3, [("SELL IT TO THE SHOP.", GOLD)], "top")]),
    ("5-sell", 0.0, 2.5, []),
    ("6-auction", 0.0, 4.0, [(0.2, 3.8, [("OR TO EACH OTHER.", GOLD)], "top")]),
    ("7-leave", 0.0, 4.0, [(0.2, 3.8, [("SPAWN IS SAFE.", CREAM), ("NOTHING ELSE IS.", RED)], "top")]),
    ("8-fight", 0.0, 8.0, [(0.2, 3.0, [("KILL SOMEONE,", CREAM)], "top"),
                            (5.0, 7.8, [("KEEP THEIR HEART.", RED)], "top")]),
    ("9-border", 0.0, 4.0, [(0.2, 3.8, [("10 WEEKS. THEN", CREAM), ("THE BORDER CLOSES.", RED)], "low")]),
    ("10-end", 0.0, 7.0, []),
]


def words(lines, where: str) -> Image.Image:
    im = Image.new("RGBA", (W, H))
    draw = ImageDraw.Draw(im)
    size, step = 92, 112
    y = 130 if where == "top" else H - 70 - step * (len(lines) - 1)
    for line, colour in lines:
        draw.text((W / 2, y), line, font=bungee(size), fill=colour, anchor="ms", stroke_width=12, stroke_fill=INK)
        y += step
    return im


def small(im: Image.Image, text: str, y: int, size: int = 26, anchor: str = "ms", x: int = W // 2) -> None:
    font = ImageFont.truetype(plain(SMALL), size)
    ImageDraw.Draw(im).text((x, y), text, font=font, fill=CREAM, anchor=anchor, stroke_width=3, stroke_fill=INK)


def plain(font: Path):
    import io

    from fontTools.ttLib import TTFont
    f = TTFont(font)
    f.flavor = None
    out = io.BytesIO()
    f.save(out)
    out.seek(0)
    return out


def end_card() -> Image.Image:
    im = Image.new("RGBA", (W, H))
    im.alpha_composite(Image.new("RGBA", (W, 400), NIGHT), (0, H - 400))
    logo(im, 880, ((W - 880) // 2, H - 372))
    draw = ImageDraw.Draw(im)
    for line, size, y, colour in (("SEASON 1 OPENS SATURDAY 30 JANUARY, 5 PM PACIFIC", 44, H - 152, GOLD),
                                  ("FREE. JAVA AND BEDROCK. NO MODS.", 34, H - 98, CREAM)):
        draw.text((W / 2, y), line, font=bungee(size), fill=colour, anchor="ms")
    small(im, HONEST, H - 40, 24)
    return im


def main(takes: Path, music: str, out: str) -> None:
    with tempfile.TemporaryDirectory() as made:
        inputs, chains, joined = [], [], ""
        pictures = 0
        for i, (take, start, long, lines) in enumerate(SHOTS):
            inputs += ["-ss", str(start), "-t", str(long), "-i", str(takes / f"{take}.mp4")]
            overlays = [(a, b, words(said, where)) for a, b, said, where in lines]
            if i == 0:
                note = Image.new("RGBA", (W, H))
                small(note, HONEST, H - 26, 24)
                overlays.append((0.6, 5.7, note))
            if take == "10-end":
                overlays.append((0.4, long, end_card()))
            SHOTS[i] = (take, start, long, overlays)
        for i, (take, _, long, overlays) in enumerate(SHOTS):
            shot = f"fps={FPS},scale={W}:{H}:flags=lanczos,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=2"
            chains.append(f"[{i}:v]{shot},trim=duration={long},format=yuv420p[s{i}_0]")
            for j, (a, b, im) in enumerate(overlays):
                file = Path(made) / f"{take}-{j}.png"
                im.save(file)
                inputs += ["-loop", "1", "-framerate", str(FPS), "-t", str(long), "-i", str(file)]
                k = len(SHOTS) + pictures
                pictures += 1
                # the words drop in over 8 frames, in four steps, like a block being placed
                drop = f"y='if(lt(t-{a},0.134),-40+10*floor((t-{a})*30),0)'"
                chains.append(f"[s{i}_{j}][{k}:v]overlay=x=0:{drop}:enable='between(t,{a},{b})'[s{i}_{j + 1}]")
            joined += f"[s{i}_{len(overlays)}]"
        total = sum(s[2] for s in SHOTS)
        chains.append(f"{joined}concat=n={len(SHOTS)}:v=1:a=0,fade=t=in:d=0.3,fade=t=out:st={total - 0.5}:d=0.5[v]")
        audio = []
        if music != "-":
            inputs += ["-i", music]
            k = len(SHOTS) + pictures
            chains.append(f"[{k}:a]atrim=duration={total},afade=t=out:st={total - 0.8}:d=0.8[a]")
            audio = ["-map", "[a]", "-c:a", "aac", "-b:a", "256k"]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(chains),
                        "-map", "[v]", *audio, "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
        print(out, total, "seconds")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
