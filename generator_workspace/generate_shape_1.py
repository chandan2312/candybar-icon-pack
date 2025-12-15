import os
import random
from PIL import Image, ImageDraw, ImageFilter

# Configuration
SOURCE_DIR = "/home/cc/Downloads/apks/borealis/res/drawable-nodpi-v4/"
OUTLINE_PATH = "/home/cc/Downloads/apks/candybar/outline_png/1.png"
OUTPUT_DIR = "/home/cc/Downloads/apks/candybar/generator_workspace/output_shape_1/"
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
        # User wants to layer the icon "again and again" to fill the space.
        # We stack progressively smaller versions on top of each other.
        # Back layers (Large) fill the outer space.
        # Front layer (Small) is the main icon.
        
        canvas = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0,0,0,0))
        
        # Define scales from Large (Background) to Small (Foreground)
        # Borealis icons have padding, so we might need to scale up quite a bit to fill corners.
        # And the final "main" icon should be sized to fit the bubble (e.g. 0.5 or 0.6 of 192px).
        
        # Range: 2.5 down to 0.35, step 0.1
        # This creates ~20 layers
        start_scale = 2.5
        end_scale = 0.35
        step = 0.1
        
        OFFSET_Y = -10 # Move icon UP by 10px
        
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
                # crop_top = center_top - offset_y
                
                base_left = (target_size - ICON_SIZE) // 2
                base_top = (target_size - ICON_SIZE) // 2
                
                left = base_left
                top = base_top - OFFSET_Y 
                right = left + ICON_SIZE
                bottom = top + ICON_SIZE
                
                # Ensure we don't crop outside bounds (though with 2.5x scale it's unlikely)
                if top < 0: top = 0
                if bottom > target_size: bottom = target_size
                # Re-adjust height if clipped (shouldn't happen with large scale)
                
                layer = scaled_icon.crop((left, top, right, bottom))
                canvas.paste(layer, (0,0), layer)
            else:
                # Paste centered
                pos_x = (ICON_SIZE - target_size) // 2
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
        # Convert to 'P' mode with adaptive palette (256 colors)
        # We need to keep alpha, so we use method=2 (FastOctree) and dither=1
        # Actually, simple .quantize() works well for RGBA -> P with transparency
        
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
        
    print(f"Processing 9 random icons for Shape 1: {selected_icons}")
    
    for icon_name in selected_icons:
        process_icon(icon_name)

if __name__ == "__main__":
    main()
