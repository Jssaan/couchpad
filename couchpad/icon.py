"""El ícono de Couchpad (bandeja y ventanas), dibujado con Pillow."""


def image(size=64):
    from PIL import Image, ImageDraw
    s = size / 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((4 * s, 4 * s, 60 * s, 60 * s), radius=14 * s, fill=(212, 212, 216, 255))
    d.rectangle((18 * s, 24 * s, 46 * s, 40 * s), fill=(17, 17, 19, 255))
    d.rectangle((26 * s, 40 * s, 38 * s, 46 * s), fill=(17, 17, 19, 255))
    return img
