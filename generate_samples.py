import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def create_sample_images():
    samples_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "samples")
    os.makedirs(samples_dir, exist_ok=True)
    
    # 1. Normal Healthy Skin Sample
    # Natural wheatish skin tone (RGB around 210, 165, 130) with natural skin texture/grain
    np.random.seed(42)
    w, h = 300, 300
    base_r = 215 + np.random.normal(0, 4, (h, w))
    base_g = 170 + np.random.normal(0, 4, (h, w))
    base_b = 135 + np.random.normal(0, 4, (h, w))
    normal_arr = np.stack([base_r, base_g, base_b], axis=2).clip(0, 255).astype(np.uint8)
    normal_img = Image.fromarray(normal_arr)
    normal_img = normal_img.filter(ImageFilter.SMOOTH_MORE)
    normal_img.save(os.path.join(samples_dir, "sample_normal.jpg"), quality=95)
    print("Created sample_normal.jpg")
    
    # 2. Vitiligo Sample
    # Same base skin tone with prominent depigmented chalky-white macules (melanin loss)
    vitiligo_img = normal_img.copy()
    draw = ImageDraw.Draw(vitiligo_img)
    
    # Draw irregular depigmented patch in center
    # Vitiligo patches have lighter creamy/white center with smooth convex curves
    patch_color = (250, 248, 246)
    # Primary patch
    draw.polygon([(110, 70), (160, 60), (210, 95), (235, 150), (200, 210), (145, 225), (95, 185), (80, 120)], fill=patch_color)
    # Secondary smaller satellite macule
    draw.ellipse([50, 70, 85, 105], fill=patch_color)
    
    # Blur slightly to give organic skin border transition
    vitiligo_img = vitiligo_img.filter(ImageFilter.GaussianBlur(radius=3))
    vitiligo_img.save(os.path.join(samples_dir, "sample_vitiligo.jpg"), quality=95)
    print("Created sample_vitiligo.jpg")

if __name__ == "__main__":
    create_sample_images()
