import os
import random
from PIL import Image, ImageDraw, ImageFilter

# Configuration
SOURCE_DIR = "/home/cc/Downloads/apks/borealis/res/drawable-nodpi-v4/"
OUTLINE_PATH = "/home/cc/Downloads/apks/candybar/outline_png/2.png"
OUTPUT_DIR = "/home/cc/Downloads/apks/candybar/generator_workspace/output_shape_2/"
ICON_SIZE = 192

def create_transparency_mask(outline_img):
    """
    Creates a mask to hide the White Background of the outline.
    Logic:
    - Threshold: White (>240) -> Transparent (0)
    - Erode: Shrink opaque area to remove white halos.
    """
    # Convert to RGBA
    outline = outline_img.convert("RGBA")
    datas = outline.getdata()
    
    new_data = []
    for item in datas:
        # Strict Threshold for White
        # item is (R, G, B, A)
        if item[0] > 240 and item[1] > 240 and item[2] > 240 and item[3] > 200:
            new_data.append(0) # Transparent
        else:
            new_data.append(255) # Opaque
            
    mask = Image.new("L", outline.size)
    mask.putdata(new_data)
    
    # Erode the mask to remove white edges/halos
    # MinFilter(3) shrinks the white (255) area by 1 pixel radius
    mask = mask.filter(ImageFilter.MinFilter(3))
    
    return mask

def process_icon(icon_name):
    try:
        # 1. Load Source Icon (Borealis)
        icon_path = os.path.join(SOURCE_DIR, icon_name)
        if not os.path.exists(icon_path):
            return
        icon = Image.open(icon_path).convert("RGBA")
        
        # 2. Load Outline and Resize to Target Size (192x192)
        outline = Image.open(OUTLINE_PATH).convert("RGBA")
        if outline.size != (ICON_SIZE, ICON_SIZE):
            outline = outline.resize((ICON_SIZE, ICON_SIZE), Image.LANCZOS)
            
        # 3. Create "Concentric Zoom Fill" Background
        
        canvas = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0,0,0,0))
        
        # Range: 2.5 down to 0.45, step 0.1
        start_scale = 2.5
        end_scale = 0.45
        step = 0.1
        
        # OFFSETS FOR SHAPE 2 (Speech Bubble)
        # Adjusted: Left to 3 (5->3), Down 3 (-10->-7)
        OFFSET_X = 3
        OFFSET_Y = -7 
        
        current_scale = start_scale
        while current_scale >= end_scale:
            # Calculate size
            target_size = int(ICON_SIZE * current_scale)
            
            # Resize icon
            scaled_icon = icon.resize((target_size, target_size), Image.LANCZOS)
            
            # Center Crop/Paste
            if target_size > ICON_SIZE:
                # Crop center
                # To move content UP (negative offset), we shift the crop window DOWN (positive direction)
                # To move content RIGHT (positive offset), we shift the crop window LEFT (negative direction)
                
                base_left = (target_size - ICON_SIZE) // 2
                base_top = (target_size - ICON_SIZE) // 2
                
                left = base_left - OFFSET_X
                top = base_top - OFFSET_Y 
                right = left + ICON_SIZE
                bottom = top + ICON_SIZE
                
                # Ensure we don't crop outside bounds
                if left < 0: left = 0
                if top < 0: top = 0
                if right > target_size: right = target_size
                if bottom > target_size: bottom = target_size
                
                # If crop area is smaller than canvas (due to bounds), we need to handle that.
                # But with 2.5x scale, it should be fine.
                
                layer = scaled_icon.crop((left, top, right, bottom))
                
                # If layer is smaller than canvas (due to clipping), paste it at 0,0 (or offset?)
                # For simplicity, assume large scale covers it.
                canvas.paste(layer, (0,0), layer)
            else:
                # Paste centered
                pos_x = (ICON_SIZE - target_size) // 2 + OFFSET_X
                pos_y = (ICON_SIZE - target_size) // 2 + OFFSET_Y
                canvas.paste(scaled_icon, (pos_x, pos_y), scaled_icon)
                
            current_scale -= step
            
        # 4. Overlay the Outline
        canvas.paste(outline, (0,0), outline)
        
        # 5. Apply Reverse Mask (Convert White to Transparent)
        final_mask = create_transparency_mask(outline)
        canvas.putalpha(final_mask)
        
        # 6. Save
        output_path = os.path.join(OUTPUT_DIR, icon_name)
        
        # Quantize to reduce file size (Target: 5-10KB)
        quantized_canvas = canvas.quantize(colors=256, method=2, kmeans=1, dither=Image.FLOYDSTEINBERG)
        
        quantized_canvas.save(output_path, optimize=True)
        print(f"Generated: {output_path}")
        
    except Exception as e:
        print(f"Error processing {icon_name}: {e}")

def main():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    all_icons = [f for f in os.listdir(SOURCE_DIR) if f.endswith(".png")]
    
    # Pick 9 random icons
    if len(all_icons) < 9:
        selected_icons = all_icons
    else:
        selected_icons = random.sample(all_icons, 9)
        
    print(f"Processing 9 random icons for Shape 2: {selected_icons}")
    
    for icon_name in selected_icons:
        process_icon(icon_name)

if __name__ == "__main__":
    main()
