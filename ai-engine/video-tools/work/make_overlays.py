from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = Path(r"c:\Users\rabit.mansuri\NAZAR\ai-engine\video-tools\work\overlays")
OUT_DIR.mkdir(parents=True, exist_ok=True)

FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_SEMI = r"C:\Windows\Fonts\seguisb.ttf"
FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"

def draw_glass_card(w, h, x, y, bw, bh, radius=14, border_rgba=(96, 165, 250, 90), fill_rgba=(15, 23, 42, 215)):
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    # Soft drop shadow
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([x, y + 6, x + bw, y + bh + 6], radius=radius, fill=(0, 0, 0, 125))
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    base = Image.alpha_composite(base, shadow)

    # Glass card
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([x, y, x + bw, y + bh], radius=radius, fill=fill_rgba, outline=border_rgba, width=2)
    return Image.alpha_composite(base, card)

def make_intro_card():
    img = draw_glass_card(1920, 1080, 56, 52, 650, 148, radius=16)
    d = ImageDraw.Draw(img)
    f_pill = ImageFont.truetype(FONT_SEMI, 15)
    f_title = ImageFont.truetype(FONT_BOLD, 44)
    f_sub = ImageFont.truetype(FONT_REG, 22)

    # Accent pill
    d.rounded_rectangle([80, 72, 345, 100], radius=14, fill=(37, 99, 235, 235))
    d.text((94, 75), "ROAD SAFETY HACKATHON 2027", font=f_pill, fill=(255, 255, 255, 255))
    d.text((80, 108), "NAZAR", font=f_title, fill=(255, 255, 255, 255))
    d.text((80, 160), "Near-miss Analytics & Zone-based Alert Response", font=f_sub, fill=(191, 219, 254, 255))
    img.save(OUT_DIR / "ov_s1.png")

def make_pill(filename, num, title, x=48, y=38):
    f_num = ImageFont.truetype(FONT_BOLD, 17)
    f_txt = ImageFont.truetype(FONT_SEMI, 20)
    tmp = Image.new("RGBA", (10, 10))
    td = ImageDraw.Draw(tmp)
    tw = td.textlength(title, font=f_txt)
    bw = int(76 + tw + 28)
    bh = 48

    img = draw_glass_card(1920, 1080, x, y, bw, bh, radius=24)
    d = ImageDraw.Draw(img)
    # Number badge pill
    d.rounded_rectangle([x + 8, y + 8, x + 52, y + bh - 8], radius=16, fill=(37, 99, 235, 255))
    d.text((x + 20, y + 12), num, font=f_num, fill=(255, 255, 255, 255))
    d.text((x + 64, y + 10), title, font=f_txt, fill=(248, 250, 252, 255))
    img.save(OUT_DIR / filename)

def make_closing_card():
    img = draw_glass_card(1920, 1080, 56, 52, 540, 118, radius=16)
    d = ImageDraw.Draw(img)
    f_title = ImageFont.truetype(FONT_BOLD, 34)
    f_sub = ImageFont.truetype(FONT_REG, 20)
    d.rounded_rectangle([76, 74, 82, 148], radius=3, fill=(59, 130, 246, 255))
    d.text((98, 70), "NAZAR  ·  Thank You", font=f_title, fill=(255, 255, 255, 255))
    d.text((98, 120), "Road Safety Hackathon 2027  |  Rabit Mansuri", font=f_sub, fill=(191, 219, 254, 255))
    img.save(OUT_DIR / "ov_s5.png")

if __name__ == "__main__":
    make_intro_card()
    make_pill("ov_s2.png", "01", "Indian Road Safety Challenge", x=48, y=38)
    make_pill("ov_s3.png", "02", "NAZAR AI Detection & Tracking (Real Output)", x=48, y=38)
    make_pill("ov_s4.png", "03", "Live NAZAR Web Platform", x=540, y=12)
    make_closing_card()
    print("Generated all 5 sleek overlays.")
