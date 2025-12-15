import os
import sys
import random
from PIL import Image, ImageOps, ImageDraw, ImageFilter

# Configuration
SOURCE_DIR = "/home/cc/Downloads/apks/pixel/res/drawable-nodpi-v4"
FRAME_DIR = "/home/cc/Downloads/apks/candybar/icon_outline"
OUTPUT_DIR = "/home/cc/Downloads/apks/candybar/generator_workspace/output_pixelator"

ICON_SIZE = 512
PIXEL_GRID_SIZE = 48 

# Frame Configuration: Normalized scales for consistent visual proportion
# Aiming for ~48-50% width for most shapes to keep visual weight# Frame Configuration: Normalized scales for consistent visual proportion
# Aiming for ~48-50% width for most shapes to keep visual weight similar
FRAME_CONFIG = {
    "1.png":   {"offset": (0, 0),    "scale": 0.48, "seeds": [(256, 256)]}, # Cloud
    "2.png":   {"offset": (20, -20), "scale": 0.46, "seeds": [(230, 230), (256, 450)]}, # Speech Round + Star at bottom
    "3.png":   {"offset": (0, 0),    "scale": 0.48, "seeds": [(256, 256)]}, # Cloud 2
    "4.png":   {"offset": (0, 0),    "scale": 0.44, "seeds": [(256, 256)]}, # Blast
    "5.png":   {"offset": (0, 0),    "scale": 0.46, "seeds": [(256, 256)]}, # Zap
    "6.png":   {"offset": (0, -15),  "scale": 0.46, "seeds": [(256, 240)]}, # Speech 2
    "7.png":   {"offset": (0, 0),    "scale": 0.48, "seeds": [(256, 256)]}, # Cloud 3
    "8.png":   {"offset": (0, -20),  "scale": 0.44, "seeds": [(256, 230)]}, # Speech Spiked
    "9.png":   {"offset": (0, -10),  "scale": 0.48, "seeds": [(256, 256)]}, # Cloud 4
}

def add_white_outline(image, thickness=10):
    """Adds a white outline/stroke around the opaque parts of the image."""
    alpha = image.split()[3]
    stroke_mask = alpha
    for _ in range(thickness):
        stroke_mask = stroke_mask.filter(ImageFilter.MaxFilter(3))
    stroke_layer = Image.new("RGBA", image.size, (255, 255, 255, 255))
    stroke_layer.putalpha(stroke_mask)
    final = Image.new("RGBA", image.size, (0,0,0,0))
    final.paste(stroke_layer, (0,0), stroke_layer)
    final.paste(image, (0,0), image)
    return final

def create_halftone_overlay(size, color=(0,0,0,30)):
    """Creates a subtle halftone pattern."""
    pattern = Image.new("RGBA", size, (0,0,0,0))
    draw = ImageDraw.Draw(pattern)
    spacing = 8
    dot_size = 3
    for y in range(0, size[1], spacing):
        for x in range(0, size[0], spacing):
            offset = (spacing // 2) if (y // spacing) % 2 == 1 else 0
            draw.ellipse([(x + offset, y), (x + offset + dot_size, y + dot_size)], fill=color)
    return pattern

def get_smart_background_color(image):
    """
    Determines the best background fill color.
    1. Checks corners/edges. If opaque and consistent, uses that (extends background).
    2. If transparent edges, calculates dominant color of the non-transparent content.
    """
    w, h = image.size
    # Check 4 corners
    corners = [
        image.getpixel((0, 0)),
        image.getpixel((w-1, 0)),
        image.getpixel((0, h-1)),
        image.getpixel((w-1, h-1))
    ]
    
    # Check alpha of corners
    opaque_corners = [c for c in corners if c[3] > 200]
    
    if len(opaque_corners) == 4:
        # All corners are opaque. Are they similar color?
        # Just average them
        r = sum(c[0] for c in opaque_corners) // 4
        g = sum(c[1] for c in opaque_corners) // 4
        b = sum(c[2] for c in opaque_corners) // 4
        return (r, g, b)
    
    # If corners are transparent, FALLBACK TO WHITE.
    # Do NOT use dominant color, as it might blend with the icon (e.g. Red logo on Red bg).
    # White provides a clean, standard sticker look.
    return (255, 255, 255)

def get_bubble_mask(frame, seeds=[(256, 256)]):
    """Generates a mask for the INSIDE of the bubble frame."""
    alpha = frame.split()[3]
    temp = Image.new("L", frame.size, 0)
    temp.paste(alpha, (0,0))
    temp = temp.point(lambda p: 255 if p > 50 else 0)
    
    # Flood fill from ALL seed points
    for seed in seeds:
        try:
            ImageDraw.floodfill(temp, seed, 128, thresh=50)
        except Exception:
            pass
            
    mask = temp.point(lambda p: 255 if p == 128 else 0)
    
    # DILATE the mask to trap it under the border (Fixes white gap)
    # 3-4 pixels should be enough to go under the black stroke
    for _ in range(4):
        mask = mask.filter(ImageFilter.MaxFilter(3))
        
    return mask

def process_icon(icon_name, frame_path, output_path):
    try:
        frame_filename = os.path.basename(frame_path)
        config = FRAME_CONFIG.get(frame_filename, {"offset": (0,0), "scale": 0.48, "seeds": [(256, 256)]})
        
        # 1. Load Frame
        frame = Image.open(frame_path).convert("RGBA")
        if frame.size != (ICON_SIZE, ICON_SIZE):
            frame = frame.resize((ICON_SIZE, ICON_SIZE), Image.LANCZOS)
            
        # 2. Load Source Icon
        icon_path = os.path.join(SOURCE_DIR, icon_name)
        if not os.path.exists(icon_path):
            return
            
        icon = Image.open(icon_path).convert("RGBA")
        
        # 3. Extract Smart Background Color
        bg_color = get_smart_background_color(icon)
        
        # 4. Create Bubble Fill Mask
        bubble_mask = get_bubble_mask(frame, seeds=config["seeds"])
        
        # 5. Create Colored Background with Halftone
        bg_layer = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), bg_color + (255,))
        
        # Add Halftone Texture to Background
        halftone = create_halftone_overlay((ICON_SIZE, ICON_SIZE), color=(0,0,0,40)) 
        bg_layer.paste(halftone, (0,0), halftone)
        
        bg_layer.putalpha(bubble_mask)
        
        # 6. Resize Icon (High Quality)
        target_size = int(ICON_SIZE * config["scale"])
        ratio = min(target_size/icon.width, target_size/icon.height)
        temp_size = (int(icon.width * ratio), int(icon.height * ratio))
        icon_resized = icon.resize(temp_size, Image.LANCZOS)
        
        # 7. Add White Outline (Only if edges were transparent!)
        # If we extended the background, we might NOT want a white outline?
        # Actually, user said "pick border side color to fill whitespaces".
        # If we fill with border color, the icon blends in.
        # Let's keep the outline for POP, but maybe thinner?
        # Or maybe NO outline if it's a full square icon?
        # Let's keep outline for now as it's "Comic" style.
        final_icon = add_white_outline(icon_resized, thickness=5)
        
        # 8. Composite
        final = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0,0,0,0))
        
        # A. Paste Colored Background
        final.paste(bg_layer, (0,0), bg_layer)
        
        # B. Paste Icon
        center_x = ICON_SIZE // 2
        center_y = ICON_SIZE // 2
        offset_x, offset_y = config["offset"]
        pos_x = center_x - (final_icon.width // 2) + offset_x
        pos_y = center_y - (final_icon.height // 2) + offset_y
        
        final.paste(final_icon, (pos_x, pos_y), final_icon)
        
        # C. Paste Frame
        final.paste(frame, (0, 0), frame)
        
        # 5. Save
        final.save(output_path)
        print(f"Generated (SmartFill): {output_path}")
        
    except Exception as e:
        print(f"Error processing {icon_name}: {e}")

def main():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    frames = [f for f in os.listdir(FRAME_DIR) if f.endswith(".png")]
    
    # Generate samples for 9 RANDOM icons
    all_icons = [f for f in os.listdir(SOURCE_DIR) if f.endswith(".png")]
    
    if len(all_icons) < 9:
        selected_icons = all_icons
    else:
        selected_icons = random.sample(all_icons, 9)
        
    print(f"Processing 9 random icons: {selected_icons}")
    
    print(f"Processing 9 random icons: {selected_icons}")
    
    # FORCE TEST: ONLY USE 2.png (Style 2)
    target_frame = "2.png"
    
    for icon_name in selected_icons:
        process_icon(icon_name, os.path.join(FRAME_DIR, target_frame), os.path.join(OUTPUT_DIR, icon_name))


if __name__ == "__main__":
    main()
