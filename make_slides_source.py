import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
os.makedirs("demo_slides", exist_ok=True)

QR_PATH = "/home/deploy/projects/testlinks-9/.bein/uploads/QqbempIwMKA0DKd_NOG Coupons.png"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

def get_font(size, bold=True):
    path = FONT_BOLD if bold else FONT_REG
    return ImageFont.truetype(path, size)

def create_base_canvas():
    # Elegant deep gradient background (Navy/Slate #0A0F1D to #131E3A)
    im = Image.new("RGBA", (W, H), (10, 15, 29, 255))
    d = ImageDraw.Draw(im)
    
    # Subtle top accent bar (Gold / Amber brand color)
    d.rectangle([0, 0, W, 8], fill=(217, 119, 6, 255))
    
    # Subtle glow in the top-left corner
    for r in range(400, 0, -20):
        alpha = int(12 * (1 - r / 400))
        d.ellipse([-100 - r, -100 - r, 300 + r, 300 + r], fill=(30, 58, 138, alpha))
        
    return im

def draw_phone_mockup(base, screenshot_path, center_x, center_y, target_h=920):
    # Load screenshot
    sc = Image.open(screenshot_path).convert("RGBA")
    aspect = sc.width / sc.height
    phone_h = target_h
    phone_w = int(phone_h * aspect)
    
    sc_resized = sc.resize((phone_w, phone_h), Image.Resampling.LANCZOS)
    
    # Make phone frame with rounded corners
    corner_radius = 42
    border_thick = 12
    total_w = phone_w + border_thick * 2
    total_h = phone_h + border_thick * 2
    
    # Outer frame
    frame = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    fd = ImageDraw.Draw(frame)
    
    # Outer dark titanium bezel
    fd.rounded_rectangle([0, 0, total_w, total_h], radius=corner_radius, fill=(30, 41, 59, 255), outline=(71, 85, 105, 255), width=3)
    
    # Mask screenshot to inner rounded rect
    mask = Image.new("L", (phone_w, phone_h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, phone_w, phone_h], radius=corner_radius - 8, fill=255)
    
    # Paste screenshot inside frame
    frame.paste(sc_resized, (border_thick, border_thick), mask)
    
    # Add shadow
    shadow_pad = 40
    shadow = Image.new("RGBA", (total_w + shadow_pad * 2, total_h + shadow_pad * 2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([shadow_pad, shadow_pad + 10, shadow_pad + total_w, shadow_pad + total_h + 10], radius=corner_radius + 4, fill=(0, 0, 0, 180))
    shadow = shadow.filter(ImageFilter.GaussianBlur(24))
    
    # Paste shadow then frame onto base
    top_left_x = center_x - total_w // 2
    top_left_y = center_y - total_h // 2
    
    base.paste(shadow, (top_left_x - shadow_pad, top_left_y - shadow_pad), shadow)
    base.paste(frame, (top_left_x, top_left_y), frame)
    return total_w

# ================= SLIDE 1: INTRO & QR CODE =================
def build_slide1():
    im = create_base_canvas()
    d = ImageDraw.Draw(im)
    
    # Header badge
    d.rounded_rectangle([80, 70, 480, 125], radius=12, fill=(217, 119, 6, 40), outline=(217, 119, 6, 200), width=2)
    d.text((105, 83), "PORT HARCOURT · SPECIAL PORTAL", font=get_font(20, True), fill=(245, 158, 11, 255))
    
    # Big Title
    d.text((80, 160), "Night of Glory", font=get_font(72, True), fill=(255, 255, 255, 255))
    d.text((80, 250), "Coupon Upload Portal", font=get_font(52, True), fill=(56, 189, 248, 255))
    
    # Subtitle / instructions
    d.text((80, 345), "Upload & record all coupons instantly from your phone.", font=get_font(30, False), fill=(203, 213, 225, 255))
    
    # Instructions Box on Left
    d.rounded_rectangle([80, 420, 840, 840], radius=20, fill=(15, 23, 42, 220), outline=(51, 65, 85, 255), width=2)
    
    steps = [
        ("1", "Scan QR Code or visit link on your phone"),
        ("2", "Sign in with your Phone & Chapter (No password)"),
        ("3", "Snap a photo OR type coupon details directly"),
        ("4", "Instant confirmation · Works fully offline")
    ]
    
    sy = 460
    for num, txt in steps:
        d.ellipse([110, sy, 165, sy + 55], fill=(37, 99, 235, 255))
        d.text((127, sy + 10), num, font=get_font(30, True), fill=(255, 255, 255, 255))
        # wrap text if needed
        d.text((190, sy + 12), txt, font=get_font(24, True), fill=(241, 245, 249, 255))
        sy += 95
        
    # QR Code on Right (Giant, clean presentation)
    qr = Image.open(QR_PATH).convert("RGBA")
    # Resize QR code to 560x560
    qr_w = 560
    qr_res = qr.resize((qr_w, qr_w), Image.Resampling.LANCZOS)
    
    qr_box_x = 1140
    qr_box_y = 150
    # White card behind QR for maximum scan readability
    card_pad = 30
    d.rounded_rectangle([qr_box_x - card_pad, qr_box_y - card_pad, qr_box_x + qr_w + card_pad, qr_box_y + qr_w + card_pad + 120], radius=24, fill=(255, 255, 255, 255))
    im.paste(qr_res, (qr_box_x, qr_box_y), qr_res)
    
    # Link banner inside QR card
    d.rectangle([qr_box_x - card_pad, qr_box_y + qr_w + 10, qr_box_x + qr_w + card_pad, qr_box_y + qr_w + card_pad + 120], fill=(248, 250, 252, 255))
    d.text((qr_box_x + 30, qr_box_y + qr_w + 20), "Direct Link:", font=get_font(20, False), fill=(100, 116, 139, 255))
    d.text((qr_box_x + 30, qr_box_y + qr_w + 50), "https://bit.ly/nog-upload", font=get_font(34, True), fill=(37, 99, 235, 255))
    
    # Bottom callout
    d.text((80, 920), "Live and ready for all Church workers & departments.", font=get_font(26, False), fill=(148, 163, 184, 255))
    
    im.convert("RGB").save("demo_slides/s1.png", quality=95)
    print("Slide 1 generated")

# ================= SLIDE 2: STEP 1 - SIGN IN =================
def build_slide2():
    im = create_base_canvas()
    d = ImageDraw.Draw(im)
    
    # Left Content Column
    d.rounded_rectangle([80, 70, 260, 130], radius=14, fill=(37, 99, 235, 255))
    d.text((105, 83), "STEP 1", font=get_font(28, True), fill=(255, 255, 255, 255))
    
    d.text((80, 170), "Quick & Easy Sign In", font=get_font(58, True), fill=(255, 255, 255, 255))
    d.text((80, 255), "No passwords or complicated codes.", font=get_font(32, False), fill=(148, 163, 184, 255))
    
    # 3 Big Guidance Cards
    cards = [
        ("1. Enter Phone Number", "Type in your regular WhatsApp or active phone number."),
        ("2. Choose Your Chapter", "Tap the chapter picker to choose the chapter you represent."),
        ("3. Tap Enter", "You are logged in immediately. Your login stays saved!")
    ]
    cy = 340
    for title, desc in cards:
        d.rounded_rectangle([80, cy, 980, cy + 150], radius=18, fill=(15, 23, 42, 230), outline=(51, 65, 85, 255), width=2)
        d.text((115, cy + 28), title, font=get_font(32, True), fill=(245, 158, 11, 255))
        d.text((115, cy + 82), desc, font=get_font(24, False), fill=(226, 232, 240, 255))
        cy += 180
        
    # Large Phone Mockup on Right
    draw_phone_mockup(im, "demo_assets/02_signin_filled.png", center_x=1440, center_y=540, target_h=930)
    
    im.convert("RGB").save("demo_slides/s2.png", quality=95)
    print("Slide 2 generated")

# ================= SLIDE 3: STEP 2A - TAKE PICTURE =================
def build_slide3():
    im = create_base_canvas()
    d = ImageDraw.Draw(im)
    
    # Left Content Column
    d.rounded_rectangle([80, 70, 280, 130], radius=14, fill=(16, 185, 129, 255))
    d.text((105, 83), "STEP 2A", font=get_font(28, True), fill=(255, 255, 255, 255))
    
    d.text((80, 170), "Upload By Camera", font=get_font(58, True), fill=(255, 255, 255, 255))
    d.text((80, 255), "Fast photo capture with instant preview.", font=get_font(32, False), fill=(148, 163, 184, 255))
    
    cards = [
        ("1. Tap 'Take picture'", "Opens your camera to snap the physical paper coupon."),
        ("2. Nearest Collection Region", "Confirm the region where the coupon was collected."),
        ("3. Tap 'Save Coupon'", "Instant zero-wait upload. Saved to your database on the spot!")
    ]
    cy = 340
    for title, desc in cards:
        d.rounded_rectangle([80, cy, 980, cy + 150], radius=18, fill=(15, 23, 42, 230), outline=(51, 65, 85, 255), width=2)
        d.text((115, cy + 28), title, font=get_font(32, True), fill=(52, 211, 153, 255))
        d.text((115, cy + 82), desc, font=get_font(24, False), fill=(226, 232, 240, 255))
        cy += 180
        
    draw_phone_mockup(im, "demo_assets/06_photo_preview.png", center_x=1440, center_y=540, target_h=930)
    
    im.convert("RGB").save("demo_slides/s3.png", quality=95)
    print("Slide 3 generated")

# ================= SLIDE 4: STEP 2B - MANUAL TYPE IN =================
def build_slide4():
    im = create_base_canvas()
    d = ImageDraw.Draw(im)
    
    # Left Content Column
    d.rounded_rectangle([80, 70, 280, 130], radius=14, fill=(245, 158, 11, 255))
    d.text((105, 83), "STEP 2B", font=get_font(28, True), fill=(255, 255, 255, 255))
    
    d.text((80, 170), "Or Type It In Directly", font=get_font(58, True), fill=(255, 255, 255, 255))
    d.text((80, 255), "Convenient manual entry without camera.", font=get_font(32, False), fill=(148, 163, 184, 255))
    
    cards = [
        ("1. Tap 'Type it in'", "Opens a clean popup right on your screen."),
        ("2. Enter Name & Phone", "Type the attendee's name and phone number from the coupon."),
        ("3. Tap 'Save and close'", "Auto-confirmed instantly! Or tap 'Save & add another' for speed.")
    ]
    cy = 340
    for title, desc in cards:
        d.rounded_rectangle([80, cy, 980, cy + 150], radius=18, fill=(15, 23, 42, 230), outline=(51, 65, 85, 255), width=2)
        d.text((115, cy + 28), title, font=get_font(32, True), fill=(251, 191, 36, 255))
        d.text((115, cy + 82), desc, font=get_font(24, False), fill=(226, 232, 240, 255))
        cy += 180
        
    draw_phone_mockup(im, "demo_assets/04_type_modal.png", center_x=1440, center_y=540, target_h=930)
    
    im.convert("RGB").save("demo_slides/s4.png", quality=95)
    print("Slide 4 generated")

# ================= SLIDE 5: CONFIRMATION & OFFLINE READY =================
def build_slide5():
    im = create_base_canvas()
    d = ImageDraw.Draw(im)
    
    # Left Content Column
    d.rounded_rectangle([80, 70, 260, 130], radius=14, fill=(139, 92, 246, 255))
    d.text((105, 83), "STEP 3", font=get_font(28, True), fill=(255, 255, 255, 255))
    
    d.text((80, 170), "Confirmed & Offline Ready", font=get_font(58, True), fill=(255, 255, 255, 255))
    d.text((80, 255), "Zero-wait UI designed for busy events.", font=get_font(32, False), fill=(148, 163, 184, 255))
    
    cards = [
        ("Instant Confirmation", "Every uploaded coupon displays 'Confirmed' and 'Synced'."),
        ("Works 100% Offline", "If church internet is down, everything saves locally to your phone."),
        ("Automatic Background Sync", "When connection is restored, all coupons sync silently!")
    ]
    cy = 340
    for title, desc in cards:
        d.rounded_rectangle([80, cy, 980, cy + 150], radius=18, fill=(15, 23, 42, 230), outline=(51, 65, 85, 255), width=2)
        d.text((115, cy + 28), title, font=get_font(32, True), fill=(196, 181, 253, 255))
        d.text((115, cy + 82), desc, font=get_font(24, False), fill=(226, 232, 240, 255))
        cy += 180
        
    draw_phone_mockup(im, "demo_assets/07_after_photo_save.png", center_x=1440, center_y=540, target_h=930)
    
    im.convert("RGB").save("demo_slides/s5.png", quality=95)
    print("Slide 5 generated")

# ================= SLIDE 6: OUTRO & FINAL SCAN =================
def build_slide6():
    im = create_base_canvas()
    d = ImageDraw.Draw(im)
    
    # Centered Header
    d.text((W // 2 - 420, 70), "Port Harcourt Night of Glory", font=get_font(54, True), fill=(255, 255, 255, 255))
    d.text((W // 2 - 490, 150), "Start Uploading Your Coupons Now!", font=get_font(52, True), fill=(56, 189, 248, 255))
    
    # Big QR Code in Center
    qr = Image.open(QR_PATH).convert("RGBA")
    qr_w = 480
    qr_res = qr.resize((qr_w, qr_w), Image.Resampling.LANCZOS)
    
    qr_x = W // 2 - qr_w // 2
    qr_y = 260
    card_pad = 25
    d.rounded_rectangle([qr_x - card_pad, qr_y - card_pad, qr_x + qr_w + card_pad, qr_y + qr_w + card_pad], radius=24, fill=(255, 255, 255, 255))
    im.paste(qr_res, (qr_x, qr_y), qr_res)
    
    # URL Banner below QR
    banner_w = 840
    banner_h = 100
    bx = W // 2 - banner_w // 2
    by = qr_y + qr_w + 50
    d.rounded_rectangle([bx, by, bx + banner_w, by + banner_h], radius=20, fill=(37, 99, 235, 255), outline=(96, 165, 250, 255), width=2)
    d.text((bx + 110, by + 26), "https://bit.ly/nog-upload", font=get_font(44, True), fill=(255, 255, 255, 255))
    
    d.text((W // 2 - 340, by + 130), "Thank you and God bless you richly!", font=get_font(34, True), fill=(245, 158, 11, 255))
    
    im.convert("RGB").save("demo_slides/s6.png", quality=95)
    print("Slide 6 generated")

build_slide1()
build_slide2()
build_slide3()
build_slide4()
build_slide5()
build_slide6()
print("All 6 slides generated successfully!")