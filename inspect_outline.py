from PIL import Image
import os

img = Image.open("/home/cc/Downloads/apks/candybar/outline_png/1.png").convert("RGBA")
w, h = img.size
print(f"Size: {w}x{h}")
print(f"Corner (0,0): {img.getpixel((0,0))}")
print(f"Center ({w//2},{h//2}): {img.getpixel((w//2, h//2))}")
