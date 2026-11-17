#!/usr/bin/env python3
"""
Rebuild church demo video:
- Voice: en-US-GuyNeural (US guy voice)
- Link: bit.ly/nog-upload (without https://)
- Video: 1920x1080 16:9 widescreen MP4
- Deployed to https://nogcoupons.dxinnovationhub.com/nog_coupon_demo_1080p.mp4
"""
import os, sys, asyncio, subprocess, json, shutil
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import edge_tts

ROOT_DIR = "/home/deploy/projects/testlinks-9"
DEMO_AUDIO = os.path.join(ROOT_DIR, "demo_audio")
DEMO_SLIDES = os.path.join(ROOT_DIR, "demo_slides")
DEMO_PARTS = os.path.join(ROOT_DIR, "demo_parts")
QR_PATH = os.path.join(ROOT_DIR, ".bein/uploads/QqbempIwMKA0DKd_NOG Coupons.png")
FINAL_MP4 = os.path.join(ROOT_DIR, "nog_coupon_demo_1080p.mp4")
WEB_MP4 = "/home/deploy/projects/sb-p139/web/nog_coupon_demo_1080p.mp4"
FFMPEG = "/home/deploy/.bein/venv/lib/python3.14/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.0.2"

os.makedirs(DEMO_AUDIO, exist_ok=True)
os.makedirs(DEMO_SLIDES, exist_ok=True)
os.makedirs(DEMO_PARTS, exist_ok=True)

# 1. AUDIO GENERATION
VOICE = "en-US-GuyNeural"
scripts = [
    ("n1", "Welcome to the Port Harcourt Night of Glory Coupon Portal. To upload your coupons, simply scan this QR code or visit bit dot l y slash nog hyphen upload on your phone."),
    ("n2", "Step one: Sign in is fast and simple. Just enter your phone number, select your chapter, and tap Enter. No passwords or codes needed!"),
    ("n3", "To upload with your camera, tap Take picture. Snap a clear photo of the coupon, confirm the nearest region where it was collected, and tap Save Coupon."),
    ("n4", "You can also enter coupons manually. Tap Type it in, enter the name and phone number on the coupon, and tap Save and close."),
    ("n5", "Your coupon is saved immediately and appears in your list. Even if the church network is slow, it saves on your phone and syncs automatically."),
    ("n6", "It is fast, simple, and reliable. Scan the QR code now on the screen, or open bit dot l y slash nog hyphen upload on your phone. God bless you!")
]

async def gen_audio():
    print("=== Generating Voiceover with en-US-GuyNeural ===")
    for name, text in scripts:
        out_path = os.path.join(DEMO_AUDIO, f"{name}.mp3")
        communicate = edge_tts.Communicate(text, VOICE, rate="+3%")
        await communicate.save(out_path)
        print(f"Generated {out_path}")

asyncio.run(gen_audio())

# 2. SLIDE GENERATION
W, H = 1920, 1080
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

def get_font(size, bold=True):
    path = FONT_BOLD if bold else FONT_REG
    return ImageFont.truetype(path, size)

def create_base_canvas():
    im = Image.new("RGBA", (W, H), (10, 15, 29, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 8], fill=(217, 119, 6, 255))
    for r in range(400, 0, -20):
        alpha = int(12 * (1 - r / 400))
        d.ellipse([-100 - r, -100 - r, 300 + r, 300 + r], fill=(30, 58, 138, alpha))
    return im

def draw_phone_mockup(base, screenshot_path, center_x, center_y, target_h=920):
    sc = Image.open(os.path.join(ROOT_DIR, screenshot_path)).convert("RGBA")
    aspect = sc.width / sc.height
    phone_h = target_h
    phone_w = int(phone_h * aspect)
    sc_resized = sc.resize((phone_w, phone_h), Image.Resampling.LANCZOS)
    
    corner_radius = 42
    border_thick = 12
    total_w = phone_w + border_thick * 2
    total_h = phone_h + border_thick * 2
    
    frame = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    fd = ImageDraw.Draw(frame)
    fd.rounded_rectangle([0, 0, total_w, total_h], radius=corner_radius, fill=(30, 41, 59, 255), outline=(71, 85, 105, 255), width=3)
    
    mask = Image.new("L", (phone_w, phone_h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, phone_w, phone_h], radius=corner_radius - 8, fill=255)
    
    frame.paste(sc_resized, (border_thick, border_thick), mask)
    
    shadow_pad = 40
    shadow = Image.new("RGBA", (total_w + shadow_pad * 2, total_h + shadow_pad * 2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([shadow_pad, shadow_pad + 10, shadow_pad + total_w, shadow_pad + total_h + 10], radius=corner_radius + 4, fill=(0, 0, 0, 180))
    shadow = shadow.filter(ImageFilter.GaussianBlur(24))
    
    top_left_x = center_x - total_w // 2
    top_left_y = center_y - total_h // 2
    base.paste(shadow, (top_left_x - shadow_pad, top_left_y - shadow_pad), shadow)
    base.paste(frame, (top_left_x, top_left_y), frame)

def build_slide1():
    im = create_base_canvas()
    d = ImageDraw.Draw(im)
    
    d.rounded_rectangle([80, 70, 480, 125], radius=12, fill=(217, 119, 6, 40), outline=(217, 119, 6, 200), width=2)
    d.text((105, 83), "PORT HARCOURT · SPECIAL PORTAL", font=get_font(20, True), fill=(245, 158, 11, 255))
    
    d.text((80, 160), "Night of Glory", font=get_font(72, True), fill=(255, 255, 255, 255))
    d.text((80, 250), "Coupon Upload Portal", font=get_font(52, True), fill=(56, 189, 248, 255))
    d.text((80, 345), "Upload & record all coupons instantly from your phone.", font=get_font(30, False), fill=(203, 213, 225, 255))
    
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
        d.text((190, sy + 12), txt, font=get_font(24, True), fill=(241, 245, 249, 255))
        sy += 95
        
    qr = Image.open(QR_PATH).convert("RGBA")
    qr_w = 560
    qr_res = qr.resize((qr_w, qr_w), Image.Resampling.LANCZOS)
    
    qr_box_x = 1140
    qr_box_y = 150
    card_pad = 30
    d.rounded_rectangle([qr_box_x - card_pad, qr_box_y - card_pad, qr_box_x + qr_w + card_pad, qr_box_y + qr_w + card_pad + 120], radius=24, fill=(255, 255, 255, 255))
    im.paste(qr_res, (qr_box_x, qr_box_y), qr_res)
    
    d.rectangle([qr_box_x - card_pad, qr_box_y + qr_w + 10, qr_box_x + qr_w + card_pad, qr_box_y + qr_w + card_pad + 120], fill=(248, 250, 252, 255))
    d.text((qr_box_x + 30, qr_box_y + qr_w + 20), "Direct Link:", font=get_font(20, False), fill=(100, 116, 139, 255))
    d.text((qr_box_x + 30, qr_box_y + qr_w + 50), "bit.ly/nog-upload", font=get_font(38, True), fill=(37, 99, 235, 255))
    
    d.text((80, 920), "Live and ready for all Church workers & departments.", font=get_font(26, False), fill=(148, 163, 184, 255))
    
    im.convert("RGB").save(os.path.join(DEMO_SLIDES, "s1.png"), quality=95)
    print("Slide 1 generated (bit.ly/nog-upload)")

def build_slide2():
    im = create_base_canvas()
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([80, 70, 240, 125], radius=12, fill=(37, 99, 235, 60), outline=(59, 130, 246, 220), width=2)
    d.text((105, 83), "STEP 1", font=get_font(28, True), fill=(255, 255, 255, 255))
    
    d.text((80, 170), "Sign In (Instant & Simple)", font=get_font(58, True), fill=(255, 255, 255, 255))
    d.text((80, 255), "No complicated passwords or OTP codes.", font=get_font(32, False), fill=(148, 163, 184, 255))
    
    features = [
        ("Enter Phone Number", "Type in your regular WhatsApp or contact phone number."),
        ("Select Your Chapter", "Tap the Chapter button to pick from all 110 Port Harcourt regions."),
        ("Tap Enter", "You are logged in immediately. Sessions stay active on your phone!")
    ]
    cy = 340
    for title, desc in features:
        d.rounded_rectangle([80, cy, 980, cy + 150], radius=18, fill=(15, 23, 42, 230), outline=(51, 65, 85, 255), width=2)
        d.text((115, cy + 28), title, font=get_font(32, True), fill=(56, 189, 248, 255))
        d.text((115, cy + 82), desc, font=get_font(24, False), fill=(226, 232, 240, 255))
        cy += 180
        
    draw_phone_mockup(im, "demo_assets/02_signin_filled.png", center_x=1440, center_y=540, target_h=930)
    im.convert("RGB").save(os.path.join(DEMO_SLIDES, "s2.png"), quality=95)
    print("Slide 2 generated")

def build_slide3():
    im = create_base_canvas()
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([80, 70, 260, 125], radius=12, fill=(16, 185, 129, 60), outline=(52, 211, 153, 220), width=2)
    d.text((105, 83), "STEP 2A", font=get_font(28, True), fill=(255, 255, 255, 255))
    
    d.text((80, 170), "Upload With Camera", font=get_font(58, True), fill=(255, 255, 255, 255))
    d.text((80, 255), "Capture paper coupons directly with your phone camera.", font=get_font(32, False), fill=(148, 163, 184, 255))
    
    steps = [
        ("Tap 'Take picture'", "Opens your camera instantly to capture the physical coupon."),
        ("Preview Coupon Photo", "Check the photo clarity and see coupon details immediately."),
        ("Nearest Region Check", "Defaults to your chapter or select where it was collected."),
        ("Tap 'Save Coupon'", "Saved locally and queued for cloud sync in seconds!")
    ]
    cy = 330
    for title, desc in steps:
        d.rounded_rectangle([80, cy, 980, cy + 130], radius=16, fill=(15, 23, 42, 230), outline=(51, 65, 85, 255), width=2)
        d.text((115, cy + 24), title, font=get_font(28, True), fill=(52, 211, 153, 255))
        d.text((115, cy + 70), desc, font=get_font(22, False), fill=(226, 232, 240, 255))
        cy += 150
        
    draw_phone_mockup(im, "demo_assets/06_photo_preview.png", center_x=1440, center_y=540, target_h=930)
    im.convert("RGB").save(os.path.join(DEMO_SLIDES, "s3.png"), quality=95)
    print("Slide 3 generated")

def build_slide4():
    im = create_base_canvas()
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([80, 70, 260, 125], radius=12, fill=(245, 158, 11, 60), outline=(251, 191, 36, 220), width=2)
    d.text((105, 83), "STEP 2B", font=get_font(28, True), fill=(255, 255, 255, 255))
    
    d.text((80, 170), "Manual Type In (Fast Modal)", font=get_font(58, True), fill=(255, 255, 255, 255))
    d.text((80, 255), "No photo needed — ideal for typing stacks of coupons quickly.", font=get_font(32, False), fill=(148, 163, 184, 255))
    
    steps = [
        ("Tap 'Type it in'", "Opens a quick bottom-sheet popup right on your screen."),
        ("Enter Name & Phone", "Type the attendee's name and contact number."),
        ("Nearest Region", "Pre-filled with your assigned chapter automatically."),
        ("Tap 'Save and close'", "Confirmed immediately with zero waiting!")
    ]
    cy = 330
    for title, desc in steps:
        d.rounded_rectangle([80, cy, 980, cy + 130], radius=16, fill=(15, 23, 42, 230), outline=(51, 65, 85, 255), width=2)
        d.text((115, cy + 24), title, font=get_font(28, True), fill=(251, 191, 36, 255))
        d.text((115, cy + 70), desc, font=get_font(22, False), fill=(226, 232, 240, 255))
        cy += 150
        
    draw_phone_mockup(im, "demo_assets/04_type_modal.png", center_x=1440, center_y=540, target_h=930)
    im.convert("RGB").save(os.path.join(DEMO_SLIDES, "s4.png"), quality=95)
    print("Slide 4 generated")

def build_slide5():
    im = create_base_canvas()
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([80, 70, 240, 125], radius=12, fill=(139, 92, 246, 60), outline=(167, 139, 250, 220), width=2)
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
    im.convert("RGB").save(os.path.join(DEMO_SLIDES, "s5.png"), quality=95)
    print("Slide 5 generated")

def build_slide6():
    im = create_base_canvas()
    d = ImageDraw.Draw(im)
    
    d.text((W // 2 - 420, 70), "Port Harcourt Night of Glory", font=get_font(54, True), fill=(255, 255, 255, 255))
    d.text((W // 2 - 490, 150), "Start Uploading Your Coupons Now!", font=get_font(52, True), fill=(56, 189, 248, 255))
    
    qr = Image.open(QR_PATH).convert("RGBA")
    qr_w = 480
    qr_res = qr.resize((qr_w, qr_w), Image.Resampling.LANCZOS)
    
    qr_x = W // 2 - qr_w // 2
    qr_y = 260
    card_pad = 25
    d.rounded_rectangle([qr_x - card_pad, qr_y - card_pad, qr_x + qr_w + card_pad, qr_y + qr_w + card_pad], radius=24, fill=(255, 255, 255, 255))
    im.paste(qr_res, (qr_x, qr_y), qr_res)
    
    banner_w = 840
    banner_h = 100
    bx = W // 2 - banner_w // 2
    by = qr_y + qr_w + 50
    d.rounded_rectangle([bx, by, bx + banner_w, by + banner_h], radius=20, fill=(37, 99, 235, 255), outline=(96, 165, 250, 255), width=2)
    
    link_str = "bit.ly/nog-upload"
    font_link = get_font(48, True)
    tx = bx + int((banner_w - d.textlength(link_str, font=font_link)) // 2)
    d.text((tx, by + 22), link_str, font=font_link, fill=(255, 255, 255, 255))
    
    d.text((W // 2 - 340, by + 130), "Thank you and God bless you richly!", font=get_font(34, True), fill=(245, 158, 11, 255))
    
    im.convert("RGB").save(os.path.join(DEMO_SLIDES, "s6.png"), quality=95)
    print("Slide 6 generated (bit.ly/nog-upload)")

build_slide1()
build_slide2()
build_slide3()
build_slide4()
build_slide5()
build_slide6()
print("=== All 6 slides successfully generated ===")

# 3. VIDEO ASSEMBLY WITH FFMPEG
slides = [
    ("s1", "n1"),
    ("s2", "n2"),
    ("s3", "n3"),
    ("s4", "n4"),
    ("s5", "n5"),
    ("s6", "n6"),
]

concat_list = []
for s, n in slides:
    slide_img = os.path.join(DEMO_SLIDES, f"{s}.png")
    audio_file = os.path.join(DEMO_AUDIO, f"{n}.mp3")
    out_mp4 = os.path.join(DEMO_PARTS, f"{s}.mp4")
    
    cmd = [
        FFMPEG, "-y",
        "-loop", "1", "-i", slide_img,
        "-i", audio_file,
        "-af", "loudnorm=I=-16:TP=-1.5,apad=pad_dur=0.5",
        "-c:v", "libx264", "-tune", "stillimage",
        "-c:a", "aac", "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-shortest",
        out_mp4
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"Error rendering {s}:", res.stderr[-200:])
        sys.exit(1)
    else:
        print(f"Rendered {out_mp4}")
    concat_list.append(f"file '{os.path.abspath(out_mp4)}'")

list_txt = os.path.join(DEMO_PARTS, "list.txt")
with open(list_txt, "w") as f:
    f.write("\n".join(concat_list) + "\n")

cmd_concat = [
    FFMPEG, "-y",
    "-f", "concat", "-safe", "0",
    "-i", list_txt,
    "-c", "copy",
    "-movflags", "+faststart",
    FINAL_MP4
]
res = subprocess.run(cmd_concat, capture_output=True, text=True)
if res.returncode != 0:
    print("Error during concat:", res.stderr[-200:])
    sys.exit(1)

print(f"=== Successfully built {FINAL_MP4} ({os.path.getsize(FINAL_MP4)/(1024*1024):.2f} MB) ===")

# Copy to web folder
shutil.copyfile(FINAL_MP4, WEB_MP4)
print(f"Copied to {WEB_MP4}")
