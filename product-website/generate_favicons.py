import math
from PIL import Image, ImageDraw

def render_logo(size, filename):
    # Scale factor
    scale = 8
    target_size = size * scale
    
    # Create image with transparent background
    img = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Draw background rounded rect
    # 32 -> rx=6, so rx_ratio = 6/32
    rx = int(target_size * (6 / 32.0))
    draw.rounded_rectangle(
        [0, 0, target_size, target_size],
        radius=rx,
        fill=(17, 17, 20, 255) # #111114
    )
    
    # Draw star
    # Base vertices of one point: M0 -1.6 L1.8 -10 L0 -8 L-1.8 -10 Z
    # In 32x32 grid, translate is at 16, 16.
    base_vertices = [
        (0.0, -1.6),
        (1.8, -10.0),
        (0.0, -8.0),
        (-1.8, -10.0)
    ]
    
    center = target_size / 2.0
    s = target_size / 32.0 # scaling factor
    =
    # Draw 8 rotated versions of the base polygon
    for i in range(8):
        angle_deg = i * 45
        angle_rad = math.radians(angle_deg)
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)
        
        rotated_vertices = []
        for x, y in base_vertices:
            # Scale
            xs, ys = x * s, y * s
            # Rotate (clockwise)
            xr = xs * cos_a - ys * sin_a
            yr = xs * sin_a + ys * cos_a
            # Translate to center
            rotated_vertices.append((center + xr, center + yr))
            
        draw.polygon(rotated_vertices, fill=(249, 115, 22, 255)) # #f97316
        
    # Resize down with Lanczos resampling for high quality anti-aliasing
    final_img = img.resize((size, size), Image.Resampling.LANCZOS)
    final_img.save(filename, "PNG")
    print(f"Generated {filename} ({size}x{size})")

if __name__ == "__main__":
    render_logo(32, "favicon-32.png")
    render_logo(180, "apple-touch-icon.png")
