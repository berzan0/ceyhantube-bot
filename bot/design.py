"""Ceyhan Tube gönderi şablonu: 1080x1350 (4:5) JPEG."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "assets" / "Montserrat.ttf"
LOGO = ROOT / "logo.png"

W, H = 1080, 1350
NAVY = (19, 33, 60)
WHITE = (255, 255, 255)
ACCENT = (229, 57, 53)
MARGIN = 56


def font(size, weight="Bold"):
    f = ImageFont.truetype(str(FONT), size)
    f.set_variation_by_name(weight)
    return f


def tr_upper(text):
    return text.replace("i", "İ").replace("ı", "I").upper()


def logo_icon(color, size):
    """Logodaki play simgesini şeffaf arka planla çıkarır."""
    gray = Image.open(LOGO).convert("L")
    w, h = gray.size
    # Simge, logonun üst-orta bölümünde.
    region = gray.crop((int(w * .40), int(h * .17), int(w * .60), int(h * .48)))
    mask = region.point(lambda p: max(0, min(255, (190 - p) * 2)))
    mask = mask.crop(mask.point(lambda p: 255 if p > 128 else 0).getbbox())
    mask = ImageOps.contain(mask, (size, size), Image.LANCZOS)
    icon = Image.new("RGBA", mask.size, color + (0,))
    icon.putalpha(mask)
    return icon


def wrap(draw, text, fnt, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and draw.textlength(trial, font=fnt) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


def fit_headline(draw, text, width):
    for size in range(66, 37, -2):
        fnt = font(size, "ExtraBold")
        lines = wrap(draw, text, fnt, width)
        if len(lines) <= 4 and all(draw.textlength(l, font=fnt) <= width for l in lines):
            return fnt, lines
    lines = lines[:4]
    lines[-1] = lines[-1].rstrip(".,;:") + "…"
    return fnt, lines


def photo_layer(photo, height):
    """Fotoğrafı alana yerleştirir; yatay fotoğraf kırpılıp bozulmasın diye bulanık zemin kullanır."""
    photo = ImageOps.exif_transpose(photo).convert("RGB")
    ratio = (photo.width / photo.height) / (W / height)
    if 0.8 <= ratio <= 1.25:
        return ImageOps.fit(photo, (W, height), Image.LANCZOS)
    back = ImageOps.fit(photo, (W, height), Image.LANCZOS).filter(ImageFilter.GaussianBlur(30))
    back = Image.blend(back, Image.new("RGB", back.size, NAVY), .45)
    front = ImageOps.contain(photo, (W, height), Image.LANCZOS)
    # Ön fotoğrafın kenarları yumuşatılır, zemine geçiş çizgi bırakmaz.
    x, y = (W - front.width) // 2, (height - front.height) // 2
    mask = Image.new("L", front.size, 255)
    draw = ImageDraw.Draw(mask)
    fx, fy = (110 if x else 0), (110 if y else 0)
    for i in range(fy):
        a = round(255 * i / fy)
        draw.line((0, i, front.width, i), fill=a)
        draw.line((0, front.height - 1 - i, front.width, front.height - 1 - i), fill=a)
    for i in range(fx):
        a = round(255 * i / fx)
        draw.line((i, 0, i, front.height), fill=a)
        draw.line((front.width - 1 - i, 0, front.width - 1 - i, front.height), fill=a)
    back.paste(front, (x, y), mask)
    return back


def render(photo, headline, category, out_path, date_text="", handle="@ceyhantube"):
    canvas = Image.new("RGB", (W, H), NAVY)
    draw = ImageDraw.Draw(canvas)

    fnt, lines = fit_headline(draw, headline, W - 2 * MARGIN)
    line_h = int(fnt.size * 1.24)
    footer_h = 92
    panel_h = 66 + line_h * len(lines) + 24 + footer_h
    panel_top = H - panel_h

    # Fotoğraf yazı alanının içine uzanır ve yumuşak bir degrade ile laciverte karışır.
    photo_h = min(H, panel_top + 140)
    canvas.paste(photo_layer(photo, photo_h), (0, 0))
    fade_top = max(0, panel_top - 600)  # küçültülürse geçiş daralır
    ramp = Image.new("L", (1, H), 0)
    for y in range(fade_top, H):
        t = min(1.0, (y - fade_top) / (photo_h - fade_top))
        ramp.putpixel((0, y), round(255 * t * t * (3 - 2 * t)))  # smoothstep: sert kenar olmaz
    canvas.paste(Image.new("RGB", (W, H), NAVY), (0, 0), ramp.resize((W, H)))

    # Kategori etiketi, başlığın üstünde durur.
    cat_font = font(32, "ExtraBold")
    label = tr_upper(category)
    label_w = draw.textlength(label, font=cat_font)
    draw.rounded_rectangle(
        (MARGIN, panel_top - 30, MARGIN + label_w + 52, panel_top + 38), 12, fill=ACCENT)
    draw.text((MARGIN + 26, panel_top + 4), label, font=cat_font, fill=WHITE, anchor="lm")

    y = panel_top + 66
    for line in lines:
        draw.text((MARGIN, y), line, font=fnt, fill=WHITE)
        y += line_h

    foot_y = H - footer_h
    draw.line((MARGIN, foot_y, W - MARGIN, foot_y), fill=(70, 86, 118), width=2)
    mid = foot_y + footer_h // 2
    small = font(28, "SemiBold")
    draw.text((MARGIN, mid), handle, font=small, fill=(190, 201, 222), anchor="lm")
    if date_text:
        draw.text((W - MARGIN, mid), date_text, font=small, fill=(190, 201, 222), anchor="rm")

    badge(canvas, draw)
    return save(canvas, out_path)


def render_photo(photo, out_path):
    """Çoklu gönderinin sonraki sayfaları: yalnızca fotoğraf ve logo rozeti."""
    canvas = photo_layer(photo, H)
    badge(canvas, ImageDraw.Draw(canvas))
    return save(canvas, out_path)


def badge(canvas, draw):
    """Sağ üstte beyaz logo rozeti."""
    name_font = font(30, "ExtraBold")
    name = "CEYHAN TUBE"
    icon = logo_icon(NAVY, 54)
    badge_w = int(draw.textlength(name, font=name_font)) + icon.width + 58
    x0 = W - 36 - badge_w
    draw.rounded_rectangle((x0, 36, W - 36, 118), 41, fill=WHITE)
    canvas.paste(icon, (x0 + 16, 77 - icon.height // 2), icon)
    draw.text((x0 + 16 + icon.width + 14, 77), name, font=name_font, fill=NAVY, anchor="lm")


def save(canvas, out_path):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, "JPEG", quality=92)
    return out_path


if __name__ == "__main__":
    sample = Image.new("RGB", (1600, 1067))
    d = ImageDraw.Draw(sample)
    for y in range(sample.height):
        t = y / sample.height
        d.line((0, y, sample.width, y), fill=(int(120 + 90 * t), int(160 + 20 * t), int(200 - 90 * t)))
    d.text((800, 530), "ÖRNEK FOTOĞRAF", font=font(90), fill=WHITE, anchor="mm")
    render(sample, "Ceyhan'da yeni park ve yürüyüş yolu vatandaşların kullanımına açıldı",
           "Belediye", ROOT / "ornek" / "ornek.jpg", "30.11.2026")
