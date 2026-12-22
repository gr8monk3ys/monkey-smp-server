"""The pictures other sites show for us, over the rendered spawn: the link preview, the Discord banner and the
server-list banner.

    python3 marketing/art/cards.py <folder of renders> <site/public>

The folder needs hero.png and gate.png from scene.py and run.png from monkey.py. Needs Pillow, fonttools and brotli.
"""
import io
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parent.parent.parent
CREAM, RED, GOLD, INK, NIGHT = "#fff8e6", "#ff5a4d", "#f2b92f", "#15181f", "#0f3b27"


def bungee(size: int) -> ImageFont.FreeTypeFont:
    font = TTFont(REPO / "site/public/fonts/bungee-latin.woff2")
    font.flavor = None                      # Pillow reads the plain file, not the compressed one
    plain = io.BytesIO()
    font.save(plain)
    plain.seek(0)
    return ImageFont.truetype(plain, size)


def fill(picture: Path, size: tuple[int, int], focus=(0.5, 0.5), zoom=1.0) -> Image.Image:
    """The picture cropped to `size` around `focus`."""
    im = Image.open(picture).convert("RGBA")
    scale = zoom * max(size[0] / im.width, size[1] / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    x, y = (round((a - b) * f) for a, b, f in zip(im.size, size, focus, strict=True))
    return im.crop((x, y, x + size[0], y + size[1]))


def say(im: Image.Image, x: int, y: int, line: str, size: int, colour: str, anchor="ls", edge=0.13) -> None:
    ImageDraw.Draw(im).text((x, y), line, font=bungee(size), fill=colour, anchor=anchor,
                            stroke_width=round(size * edge), stroke_fill=INK)


def paste(im: Image.Image, picture: Path, height: int, at: tuple[int, int]) -> None:
    """A drawing with its empty margins cut off, its bottom left at `at`."""
    top = Image.open(picture).convert("RGBA")
    top = top.crop(top.getbbox())
    top = top.resize((round(top.width * height / top.height), height), Image.LANCZOS)
    im.alpha_composite(top, (at[0], at[1] - height))


def logo(im: Image.Image, width: int, at: tuple[int, int]) -> None:
    """The wide logo, by whole-number steps of its own pixels where it can be."""
    mark = Image.open(REPO / "marketing/logo/png/logo-1408w.png").convert("RGBA")
    mark = mark.resize((width, round(mark.height * width / mark.width)), Image.LANCZOS)
    im.alpha_composite(mark, at)


def link_preview(art: Path) -> Image.Image:
    im = Image.new("RGBA", (1200, 630), NIGHT)
    im.paste(fill(art / "hero.png", (1200, 512), (0.5, 0.62)))
    draw = ImageDraw.Draw(im)
    x, size = 44, 57
    for words, colour in (("SURVIVE. TRADE. ", CREAM), ("STEAL HEARTS.", RED)):
        say(im, x, 82, words, size, colour)
        x += round(draw.textlength(words, bungee(size)))
    logo(im, 440, (40, 531))
    font = bungee(25)
    draw.text((1160, 562), "FREE LIFESTEAL ECONOMY SMP", font=font, fill=GOLD, anchor="rs")
    draw.text((1160, 598), "JAVA + BEDROCK, NO MODS", font=font, fill=CREAM, anchor="rs")
    return im


def discord_banner(art: Path) -> Image.Image:
    """Discord shows it 240 wide above the channel list, so it's the gate and the name, big."""
    im = fill(art / "gate.png", (960, 540), (0.6, 0.2), 1.0)
    say(im, 480, 420, "MONKEY", 132, CREAM, "ms", 0.1)
    say(im, 480, 520, "SMP", 104, GOLD, "ms", 0.1)
    return im


def server_list(art: Path) -> Image.Image:
    im = fill(art / "hero.png", (468, 60), (0.5, 0.52), 1.15)
    im = Image.alpha_composite(im, Image.new("RGBA", im.size, (15, 59, 39, 150)))
    say(im, 12, 40, "MONKEY SMP", 29, CREAM, edge=0.12)
    say(im, 456, 27, "STEAL HEARTS", 17, RED, "rs", 0.14)
    say(im, 456, 50, "FREE. JAVA + BEDROCK.", 13, GOLD, "rs", 0.14)
    return im


def main(art: Path, public: Path) -> None:
    link_preview(art).convert("RGB").save(public / "img/og.jpg", quality=88, optimize=True)
    discord_banner(art).convert("RGB").save(public / "kit/discord-banner-960x540.png", optimize=True)
    server_list(art).convert("RGB").save(public / "kit/server-list-468x60.png", optimize=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
