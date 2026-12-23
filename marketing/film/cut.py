"""Cuts the trailer from the takes run.sh films: 1920 x 1080, 60 frames a second, a cut on a beat, a line of words a
shot.

    python3 marketing/film/cut.py <folder of takes> <music.wav or -> <out.mp4>

Every picture is the game's own. The first line and the last card say so, and that the players are stand-ins. Needs
ffmpeg, Pillow, fonttools and brotli (for the site's font).
"""
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "art"))
from cards import CREAM, GOLD, INK, NIGHT, RED, bungee, logo

HERE = Path(__file__).resolve().parent

W, H, FPS = 1920, 1080, 60
SMALL = HERE.parents[1] / "site/public/fonts/atkinson-next-latin.woff2"
HONEST = "Filmed in Minecraft on the Season 1 server build, before launch. Players are stand-ins."

KILL = 2.8           # when Rook falls in 8-fight; the music stops on it (bar 17, 32 seconds in)

HEARTS = (596, 700)  # the corner of the third of the screen with the row of hearts in it

# take, seconds in, seconds long, words: (from, to, [(line, colour)], where), and perhaps a corner to look closer from.
# The music has a bar every 2 seconds.
SHOTS = [
    ("1-arrive", 0.0, 6.0, [(0.6, 5.7, [("MONKEY SMP", GOLD), ("A NEW MINECRAFT SERVER", CREAM)], "low")]),
    ("2-plaza", 0.6, 4.0, [(0.2, 3.8, [("EVERYONE STARTS WITH", CREAM), ("10 HEARTS AND $0", GOLD)], "low")]),
    ("3-dig", 0.0, 4.0, [(0.2, 3.8, [("DIG SOMETHING UP.", CREAM)], "top")]),
    ("4-shop", 0.6, 4.0, [(0.2, 3.8, [("SELL IT", GOLD), ("TO THE", GOLD), ("SHOP.", GOLD)], "left")]),
    ("5-sell", 0.2, 2.0, []),
    ("6-auction", 0.0, 4.0, [(0.2, 3.8, [("OR TO", GOLD), ("EACH", GOLD), ("OTHER.", GOLD)], "left")]),
    ("7-leave", 0.0, 5.0, [(0.2, 4.8, [("SPAWN IS SAFE.", CREAM), ("NOTHING ELSE IS.", RED)], "top")]),
    ("8-fight", KILL - 3, 5.0, [(0.2, 2.8, [("KILL SOMEONE,", CREAM)], "under"),
                                (3.5, 5.0, [("KEEP THEIR HEART.", RED)], "under")]),
    ("8-fight", KILL + 4.5, 2.0, [(0.0, 1.9, [("KEEP THEIR HEART.", RED)], "under")], HEARTS),
    ("9-border", 0.0, 4.0, [(0.2, 3.8, [("10 WEEKS. THEN", CREAM), ("THE BORDER CLOSES.", RED)], "low")]),
    ("10-end", 0.0, 8.0, []),
]


def words(lines, where: str) -> Image.Image:
    im = Image.new("RGBA", (W, H))
    draw = ImageDraw.Draw(im)
    size, step = 92, 112
    x = 310 if where == "left" else W / 2                       # beside an open menu
    y = {"top": 140, "under": 250, "left": 430}.get(where, H - 100 - step * (len(lines) - 1))
    for line, colour in lines:
        draw.text((x, y), line, font=bungee(size), fill=colour, anchor="ms", stroke_width=12, stroke_fill=INK)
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


def shot(takes: Path, made: Path, n: int, start: float, long: float, overlays: list, close: tuple = ()) -> Path:
    """One shot, cut to length, with its words dropping in over 8 frames like a block being placed."""
    take = SHOTS[n][0]
    look = f"crop={W // 3}:{H // 3}:{close[0]}:{close[1]},scale={W}:{H}:flags=neighbor" if close else \
        f"scale={W}:{H}:flags=lanczos"
    hold = max(0.0, -start)                      # a take that starts too late holds its first frame
    inputs = ["-ss", str(max(0.0, start)), "-t", str(long), "-i", str(takes / f"{take}.mp4")]
    chain = [f"[0:v]fps={FPS},{look},setpts=PTS-STARTPTS,"
             f"tpad=start_mode=clone:start_duration={hold:.3f}:stop_mode=clone:stop_duration=2,"
             f"trim=duration={long},format=yuv420p[v0]"]
    for i, (a, b, im) in enumerate(overlays):
        file = made / f"{n}-{i}.png"
        im.save(file)
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", str(long), "-i", str(file)]
        drop = f"y='if(lt(t-{a},0.134),-40+10*floor((t-{a})*30),0)'"
        chain.append(f"[v{i}][{i + 1}:v]overlay=x=0:{drop}:enable='between(t,{a},{b})'[v{i + 1}]")
    out = made / f"{n}.mkv"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(chain),
                    "-map", f"[v{len(overlays)}]", "-r", str(FPS),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "8", str(out)], check=True)
    return out


def main(takes: Path, music: str, out: str) -> None:
    note = Image.new("RGBA", (W, H))
    small(note, HONEST, H - 26, 24)
    total = sum(row[2] for row in SHOTS)
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(4) as pool:
        made, jobs = Path(folder), []
        for n, (take, start, long, lines, *close) in enumerate(SHOTS):
            overlays = [(a, b, words(said, where)) for a, b, said, where in lines]
            overlays += [(0.6, 5.7, note)] if take == "1-arrive" else []
            overlays += [(0.4, long, end_card())] if take == "10-end" else []
            jobs.append(pool.submit(shot, takes, made, n, start, long, overlays, *close))
        (made / "list.txt").write_text("".join(f"file '{job.result()}'\n" for job in jobs))
        fade = f"atrim=duration={total},afade=t=out:st={total - 0.8}:d=0.8"
        sound = [] if music == "-" else ["-i", music, "-af", fade,
                                         "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k"]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                        "-i", str(made / "list.txt"),
                        *sound, "-vf", f"fade=t=in:d=0.3,fade=t=out:st={total - 0.5}:d=0.5", "-r", str(FPS),
                        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "12M", "-bufsize", "24M",
                        "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", out], check=True)
    print(out, total, "seconds")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
