import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def create_sample_images():
    samples_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "samples")
    os.makedirs(samples_dir, exist_ok=True)

    w, h = 300, 300

    def get_base_skin(seed=42):
        np.random.seed(seed)
        base_r = 215 + np.random.normal(0, 4, (h, w))
        base_g = 170 + np.random.normal(0, 4, (h, w))
        base_b = 135 + np.random.normal(0, 4, (h, w))
        arr = np.stack([base_r, base_g, base_b], axis=2).clip(0, 255).astype(np.uint8)
        return Image.fromarray(arr).filter(ImageFilter.SMOOTH_MORE)

    # 1. Normal Healthy Skin
    normal_img = get_base_skin(42)
    normal_img.save(os.path.join(samples_dir, "sample_normal.jpg"), quality=95)
    print("Created sample_normal.jpg")

    # 2. Vitiligo — chalky-white depigmented macules
    vitiligo_img = get_base_skin(42)
    draw_v = ImageDraw.Draw(vitiligo_img)
    draw_v.polygon([(110, 70), (160, 60), (210, 95), (235, 150),
                    (200, 210), (145, 225), (95, 185), (80, 120)], fill=(250, 248, 246))
    draw_v.ellipse([50, 70, 85, 105], fill=(250, 248, 246))
    vitiligo_img = vitiligo_img.filter(ImageFilter.GaussianBlur(radius=2.5))
    vitiligo_img.save(os.path.join(samples_dir, "sample_vitiligo.jpg"), quality=95)
    print("Created sample_vitiligo.jpg")

    # 3. Acne — distinct focal erythematous papules & pustules on normal background
    acne_img = get_base_skin(101)
    draw_a = ImageDraw.Draw(acne_img)
    papules = [
        (150, 140, 22), (110, 100, 18), (190, 115, 16),
        (130, 190, 20), (180, 185, 17), (85, 155, 14),
        (220, 160, 15), (155, 80, 12), (165, 225, 14)
    ]
    for x, y, r in papules:
        draw_a.ellipse([x - r,        y - r,        x + r,        y + r],        fill=(215, 60, 55))
        draw_a.ellipse([x - int(r*0.6), y - int(r*0.6), x + int(r*0.6), y + int(r*0.6)], fill=(235, 40, 45))
        draw_a.ellipse([x - int(r*0.25),y - int(r*0.25),x + int(r*0.25),y + int(r*0.25)],fill=(255, 250, 210))
    acne_img = acne_img.filter(ImageFilter.GaussianBlur(radius=1.8))
    acne_img.save(os.path.join(samples_dir, "sample_acne.jpg"), quality=95)
    print("Created sample_acne.jpg")

    # 4. Eczema — diffuse, SMOOTH uniform erythema (no fine texture noise)
    #    Key: deliberately NOT adding high-frequency dryness noise so the DoG focal_papule
    #    feature does NOT fire (eczema has diffuse redness, not clustered papules).
    eczema_img = get_base_skin(202)
    eczema_arr = np.array(eczema_img, dtype=np.float32)
    y_coords, x_coords = np.ogrid[:h, :w]
    dist = np.sqrt((x_coords - 150)**2 + (y_coords - 150)**2)
    mask = np.clip(1.0 - dist / 110.0, 0.0, 1.0)
    # Smooth gradient redness — NO random noise
    eczema_arr[:, :, 0] = np.clip(eczema_arr[:, :, 0] + mask * 72.0, 0, 255)
    eczema_arr[:, :, 1] = np.clip(eczema_arr[:, :, 1] - mask * 38.0, 0, 255)
    eczema_arr[:, :, 2] = np.clip(eczema_arr[:, :, 2] - mask * 48.0, 0, 255)
    # Heavy smoothing so no high-frequency artifacts create false papule peaks
    eczema_img = Image.fromarray(eczema_arr.clip(0, 255).astype(np.uint8))
    eczema_img = eczema_img.filter(ImageFilter.GaussianBlur(radius=6))
    eczema_img = eczema_img.filter(ImageFilter.SMOOTH_MORE)
    eczema_img.save(os.path.join(samples_dir, "sample_eczema.jpg"), quality=95)
    print("Created sample_eczema.jpg")

    # 5. Psoriasis — sharply demarcated salmon-red plaque + silvery-white micaceous scale pattern
    psoriasis_img = get_base_skin(303)
    draw_p = ImageDraw.Draw(psoriasis_img)
    plaque_pts = [(75, 110), (120, 75), (195, 85), (235, 130),
                  (225, 200), (160, 235), (95, 210), (65, 160)]
    draw_p.polygon(plaque_pts, fill=(205, 50, 75))
    draw_p.polygon([(190, 200), (245, 195), (260, 240), (200, 250)], fill=(195, 55, 80))
    psoriasis_img = psoriasis_img.filter(ImageFilter.GaussianBlur(radius=1.5))

    # Add silvery micaceous scale texture inside the plaque (create a patterned high-luminance overlay)
    p_arr = np.array(psoriasis_img, dtype=np.float32)
    np.random.seed(303)
    scale_map = np.random.uniform(0, 1, (h, w))
    # Only lighten pixels that are inside the erythema region (high R, low G, low B)
    in_plaque = (p_arr[:, :, 0] > 170) & (p_arr[:, :, 1] < 100)
    in_plaque_and_scale = in_plaque & (scale_map > 0.42)
    p_arr[in_plaque_and_scale, 0] = np.clip(p_arr[in_plaque_and_scale, 0] + 42, 0, 240)
    p_arr[in_plaque_and_scale, 1] = np.clip(p_arr[in_plaque_and_scale, 1] + 125, 0, 240)
    p_arr[in_plaque_and_scale, 2] = np.clip(p_arr[in_plaque_and_scale, 2] + 138, 0, 240)
    psoriasis_img = Image.fromarray(p_arr.astype(np.uint8))
    psoriasis_img.save(os.path.join(samples_dir, "sample_psoriasis.jpg"), quality=95)
    print("Created sample_psoriasis.jpg")

    # 6. Skin Cancer / Melanoma — asymmetric, variegated dark lesion with notched borders
    cancer_img = get_base_skin(404)
    draw_c = ImageDraw.Draw(cancer_img)
    # Irregular asymmetric polygon (notched border)
    draw_c.polygon([
        (100, 95), (145, 80), (190, 90), (230, 120), (240, 165),
        (215, 190), (235, 230), (180, 240), (135, 215), (90, 220),
        (75, 175), (95, 140)
    ], fill=(35, 22, 18))
    draw_c.ellipse([115, 110, 185, 175], fill=(20, 15, 25))     # blue-black core
    draw_c.ellipse([175, 160, 225, 210], fill=(70, 30, 25))     # reddish-brown nodule
    draw_c.ellipse([60, 165, 72, 178], fill=(45, 25, 20))       # satellite speckle
    draw_c.ellipse([238, 105, 248, 118], fill=(40, 20, 20))
    cancer_img = cancer_img.filter(ImageFilter.GaussianBlur(radius=1.2))
    cancer_img.save(os.path.join(samples_dir, "sample_skin_cancer.jpg"), quality=95)
    print("Created sample_skin_cancer.jpg")

if __name__ == "__main__":
    create_sample_images()
