import subprocess

from PIL import Image, ImageDraw, ImageFilter


def paint(size, skin, spots, locks):
    img = Image.new("RGB", (size, size), tuple(skin))

    def pixel(u, v):
        if not 0 <= u <= 1 or not 0 <= v <= 1:
            raise ValueError("UV")
        return round(u * (size - 1)), round((1 - v) * (size - 1))

    for u, v, r, *color in spots:
        x, y = pixel(u, v)
        d = max(1, round(size * r))
        mask = Image.new("L", img.size)
        ImageDraw.Draw(mask).ellipse((x - d, y - d, x + d, y + d), fill=255)
        img.paste(tuple(color), (0, 0, size, size), mask.filter(ImageFilter.GaussianBlur(d / 2)))
    for u, v in locks:
        x, y = pixel(u, v)
        ImageDraw.Draw(img).rectangle((x - 4, y - 4, x + 4, y + 4), fill=tuple(skin))
    return img


def build(c, tool, out):
    dest = out / "textures" / c["id"]
    dest.mkdir(parents=True)
    for part, size in [("body", 4096), ("hands", 2048), ("feet", 2048)]:
        for suffix, color in [
            ("", None),
            ("_n", (128, 128, 255)),
            ("_sk", (0, 0, 0)),
            ("_s", (18, 18, 18)),
        ]:
            img = (
                Image.new("RGB", (size, size), color)
                if color
                else paint(size, c["skin"], c["paint"][part], c["locks"][part])
            )
            file = out / (part + suffix + ".png")
            img.save(file)
            subprocess.run(
                [tool, "-f", "BC7_UNORM" if suffix else "BC7_UNORM_SRGB", "-o", dest, file],
                check=True,
            )
            if not (dest / (file.stem + ".dds")).is_file():
                raise ValueError("DDS output missing")
