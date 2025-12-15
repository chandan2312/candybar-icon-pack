import os
import sys
import random
from PIL import Image, ImageOps

# Configuration
SOURCE_DIR = "/home/cc/Downloads/apks/pixel/res/drawable-nodpi-v4"
FRAME_DIR = "/home/cc/Downloads/apks/candybar/icon_outline"
OUTPUT_DIR = "/home/cc/Downloads/apks/candybar/output"

ICON_SIZE = 512
ICON_SCALE_FACTOR = 0.55 # Scale pixel icon to 55% of frame size

def process_icon(icon_name, frame_path, output_path):
    try:
        # 1. Load Frame
        frame = Image.open(frame_path).convert("RGBA")
        # Resize frame to standard size if needed
        if frame.size != (ICON_SIZE, ICON_SIZE):
            frame = frame.resize((ICON_SIZE, ICON_SIZE), Image.LANCZOS)
            
        # 2. Load Source Icon
        icon_path = os.path.join(SOURCE_DIR, icon_name)
        if not os.path.exists(icon_path):
            print(f"Icon not found: {icon_name}")
            return
            
        icon = Image.open(icon_path).convert("RGBA")
        
        # 3. Resize Source Icon
        # Maintain aspect ratio, fit within scale factor
        target_size = int(ICON_SIZE * ICON_SCALE_FACTOR)
        
        # Calculate resize ratio
        ratio = min(target_size/icon.width, target_size/icon.height)
        new_size = (int(icon.width * ratio), int(icon.height * ratio))
        icon = icon.resize(new_size, Image.LANCZOS)
        
        # 4. Composite
        # Create canvas
        final = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0,0,0,0))
        
        # Paste Icon (Centered)
        icon_offset = ((ICON_SIZE - icon.width) // 2, (ICON_SIZE - icon.height) // 2)
        final.paste(icon, icon_offset, icon)
        
        # Paste Frame (Centered) - Frame goes ON TOP to cover edges/act as border
        # Assuming frame is full size 512x512
        final.paste(frame, (0, 0), frame)
        
        # 5. Save
        final.save(output_path)
        print(f"Generated: {output_path}")
        
    except Exception as e:
        print(f"Error processing {icon_name}: {e}")

def main():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    # Get list of frames
    frames = [f for f in os.listdir(FRAME_DIR) if f.endswith(".png")]
    if not frames:
        print("No frames found in icon_outline!")
        return
        
    # Get list of source icons
    all_icons = [f for f in os.listdir(SOURCE_DIR) if f.endswith(".png")]
    print(f"Found {len(all_icons)} icons to process.")
    
    # Process ALL icons
    count = 0
    for icon_name in all_icons:
        # Pick random frame
        frame_name = random.choice(frames)
        process_icon(icon_name, os.path.join(FRAME_DIR, frame_name), os.path.join(OUTPUT_DIR, icon_name))
        count += 1
        if count % 100 == 0:
            print(f"Processed {count}/{len(all_icons)} icons...")

if __name__ == "__main__":
    main()
