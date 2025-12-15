import os
import sys
from PIL import Image, ImageFilter

# Configuration
SOURCE_DIR = "/home/cc/Downloads/apks/borealis/res/drawable-nodpi-v4/"
OUTLINE_DIR = "/home/cc/Downloads/apks/candybar/outline_png/"
OUTPUT_DIR = "/home/cc/Downloads/apks/candybar/app/src/main/res/drawable-nodpi-v4/"
PROGRESS_FILE = "generation_progress.txt"
ICON_SIZE = 192

# Shape Configurations (Verified)
SHAPE_CONFIGS = {
    1: {'scale': 0.4, 'offset': (0, -10), 'outline': '1.png'},
    2: {'scale': 0.45, 'offset': (3, -7),  'outline': '2.png'},
    3: {'scale': 0.45, 'offset': (0, 0),   'outline': '3.png'},
    4: {'scale': 0.4,  'offset': (0, 0),   'outline': '4.png'},
    5: {'scale': 0.4,  'offset': (9, -5),  'outline': '5.png'},
    6: {'scale': 0.45, 'offset': (0, 0),   'outline': '6.png'},
    7: {'scale': 0.45, 'offset': (0, -15), 'outline': '7.png'},
    8: {'scale': 0.45, 'offset': (5, 0),   'outline': '8.png'},
    9: {'scale': 0.45, 'offset': (0, 0),   'outline': '9.png'},
}

def create_transparency_mask(outline_img):
    """
    Creates a mask to hide the White Background of the outline.
    Logic:
    - Threshold: White (>240) -> Transparent (0)
    - Erode: Shrink opaque area to remove white halos.
    """
    outline = outline_img.convert("RGBA")
    datas = outline.getdata()
    
    new_data = []
    for item in datas:
        # Strict Threshold for White
        if item[0] > 240 and item[1] > 240 and item[2] > 240 and item[3] > 200:
            new_data.append(0) # Transparent
        else:
            new_data.append(255) # Opaque
            
    mask = Image.new("L", outline.size)
    mask.putdata(new_data)
    
    # Erode the mask to remove white edges/halos
    mask = mask.filter(ImageFilter.MinFilter(3))
    return mask

def process_icon(icon_name, shape_id):
    try:
        config = SHAPE_CONFIGS[shape_id]
        
        # 1. Load Source Icon
        icon_path = os.path.join(SOURCE_DIR, icon_name)
        if not os.path.exists(icon_path):
            print(f"Source not found: {icon_name}")
            return False
            
        icon = Image.open(icon_path).convert("RGBA")
        
        # 2. Load Outline
        outline_path = os.path.join(OUTLINE_DIR, config['outline'])
        if not os.path.exists(outline_path):
            print(f"Outline not found: {outline_path}")
            return False
            
        outline = Image.open(outline_path).convert("RGBA")
        if outline.size != (ICON_SIZE, ICON_SIZE):
            outline = outline.resize((ICON_SIZE, ICON_SIZE), Image.LANCZOS)
            
        # 3. Concentric Zoom Fill
        canvas = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0,0,0,0))
        
        start_scale = 2.5
        end_scale = config['scale']
        step = 0.1
        
        offset_x, offset_y = config['offset']
        
        current_scale = start_scale
        while current_scale >= end_scale:
            target_size = int(ICON_SIZE * current_scale)
            scaled_icon = icon.resize((target_size, target_size), Image.LANCZOS)
            
            if target_size > ICON_SIZE:
                # Crop center
                base_left = (target_size - ICON_SIZE) // 2
                base_top = (target_size - ICON_SIZE) // 2
                
                left = base_left - offset_x
                top = base_top - offset_y 
                right = left + ICON_SIZE
                bottom = top + ICON_SIZE
                
                # Bounds check
                if left < 0: left = 0
                if top < 0: top = 0
                if right > target_size: right = target_size
                if bottom > target_size: bottom = target_size
                
                layer = scaled_icon.crop((left, top, right, bottom))
                canvas.paste(layer, (0,0), layer)
            else:
                # Paste centered
                pos_x = (ICON_SIZE - target_size) // 2 + offset_x
                pos_y = (ICON_SIZE - target_size) // 2 + offset_y
                canvas.paste(scaled_icon, (pos_x, pos_y), scaled_icon)
                
            current_scale -= step
            
        # 4. Overlay Outline
        canvas.paste(outline, (0,0), outline)
        
        # 5. Apply Mask
        final_mask = create_transparency_mask(outline)
        canvas.putalpha(final_mask)
        
        # 6. Save with Compression
        output_path = os.path.join(OUTPUT_DIR, icon_name)
        
        # Quantize (256 colors)
        quantized_canvas = canvas.quantize(colors=256, method=2, kmeans=1, dither=Image.FLOYDSTEINBERG)
        quantized_canvas.save(output_path, optimize=True)
        
        return True
        
    except Exception as e:
        print(f"Error processing {icon_name}: {e}")
        return False

FAILED_LOG_FILE = "failed_icons.txt"

def process_icon_with_retry(icon_name, shape_id, retries=1):
    attempt = 0
    while attempt <= retries:
        if process_icon(icon_name, shape_id):
            return True
        attempt += 1
        if attempt <= retries:
            print(f"Retrying {icon_name} (Attempt {attempt+1}/{retries+1})...")
    return False

def main():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    # Get all icons sorted to ensure consistent order
    all_icons = sorted([f for f in os.listdir(SOURCE_DIR) if f.endswith(".png")])
    total_icons = len(all_icons)
    print(f"Found {total_icons} icons in source.")
    
    # Check progress
    start_index = 0
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, 'r') as f:
            last_icon = f.read().strip()
            print(f"DEBUG: Last icon in progress file: '{last_icon}'")
            if last_icon in all_icons:
                start_index = all_icons.index(last_icon) + 1
                print(f"Resuming from index {start_index} (after {last_icon})")
            else:
                print(f"DEBUG: '{last_icon}' not found in all_icons list.")
                print("Last processed icon not found in list. Starting from beginning.")
    
    print(f"DEBUG: Start Index: {start_index}, Total Icons: {total_icons}", flush=True)

    if start_index >= total_icons:
        print("All icons already processed! (Start Index >= Total Icons)", flush=True)
        return

    print("Starting generation...", flush=True)
    
    for i in range(start_index, total_icons):
        icon_name = all_icons[i]
        
        # Determine Shape ID (1-9)
        # i=0 -> Shape 1, i=1 -> Shape 2, ... i=8 -> Shape 9, i=9 -> Shape 1
        shape_id = (i % 9) + 1
        
        print(f"[{i+1}/{total_icons}] Processing {icon_name} with Shape {shape_id}...")
        
        if i % 100 == 0:
            print(f"HEARTBEAT: Processed {i+1}/{total_icons} icons...", flush=True)

        try:
            if process_icon_with_retry(icon_name, shape_id):
                # Update progress file
                with open(PROGRESS_FILE, 'w') as f:
                    f.write(icon_name)
            else:
                print(f"Failed to process {icon_name} after retries.", flush=True)
                # Log failure
                with open(FAILED_LOG_FILE, 'a') as f:
                    f.write(f"{icon_name}\n")
        except Exception as e:
            print(f"CRITICAL ERROR processing {icon_name}: {e}", flush=True)
            # Log critical failure
            with open(FAILED_LOG_FILE, 'a') as f:
                f.write(f"{icon_name} (CRITICAL: {e})\n")
            # Continue to next icon instead of crashing
            continue

    print("Generation complete!", flush=True)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"SCRIPT CRASHED: {e}", flush=True)
    finally:
        print("Script execution finished.", flush=True)
