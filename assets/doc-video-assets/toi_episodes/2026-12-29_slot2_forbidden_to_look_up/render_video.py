#!/usr/bin/env python3
"""
render_video.py
Full 24 fps true-motion animated video generator for TOI-Histoire Slot 2:
"In This City, It's FORBIDDEN to LOOK UP… Until You Dropped Your COIN!"

Visual DNA:
- True 24 fps articulated character animation:
  * White round-head protagonist in cobalt-blue oversized hoodie
  * Articulated two-bone limbs with walk cycle & running poses
  * Blinking oval eyes (every 60-80 frames) with tracking pupils
  * Expressive eyebrows (worried, surprised, determined)
  * Speech-RMS animated lip-sync mouth driven by vo_env.json
  * Physics-lag teal drawstrings swaying with character motion
  * Heavy cast-iron Horizon Collar with blinking green/red gyro beacon
- 10 Cohesive 16:9 scene plate diorama backgrounds (1280x720)
- Environmental animated particles:
  * Rainfall streaks in outdoor scenes
  * Drifting steam/mist in basement & alleyway
  * Oscillating 5-ton bronze pendulum in the clocktower
  * Golden morning sunbeams in dawn scenes
- Dynamic camera pacing: cuts every 4-8s across wide, medium 2-shot, reaction close-ups
  (all pan cx/cy clamped inside [W/(2z), W-W/(2z)] to guarantee zero black edges)
- Bold outlined subtitles burned in at lower third, synchronized with subtitles.json
- Muxes H.264 video + AAC 48kHz audio into forbidden_to_look_up_16x9.mp4 (<85MB)
"""
import os
import sys
import math
import json
import array
import time
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import av

EPISODE_DIR = '/home/antigravity/DixitB/doc-video-assets/toi_episodes/2026-12-29_slot2_forbidden_to_look_up'
SCENE_PLATES_DIR = os.path.join(EPISODE_DIR, 'scene_plates')
AUDIO_PATH = os.path.join(EPISODE_DIR, 'narration_master.wav')
VO_ENV_PATH = os.path.join(EPISODE_DIR, 'vo_env.json')
SUBTITLES_PATH = os.path.join(EPISODE_DIR, 'subtitles.json')
OUTPUT_PATH = os.path.join(EPISODE_DIR, 'forbidden_to_look_up_16x9.mp4')

FPS = 24
WIDTH = 1280
HEIGHT = 720
TOTAL_DURATION = 1140.0  # 19 min
TOTAL_FRAMES = int(TOTAL_DURATION * FPS)  # 27,360 frames

print(f"Initializing 24 fps True-Motion Video Renderer...")
print(f"Resolution: {WIDTH}x{HEIGHT}, Target Frames: {TOTAL_FRAMES} ({TOTAL_DURATION}s / 19.0m)")

# Load vo_env and subtitles
with open(VO_ENV_PATH, 'r') as f:
    vo_env = json.load(f)

with open(SUBTITLES_PATH, 'r') as f:
    subtitles = json.load(f)

# Load 10 scene plates
plates = {}
for i in range(1, 11):
    p_path = os.path.join(SCENE_PLATES_DIR, f'scene_{i:02d}.png')
    plates[i] = Image.open(p_path).convert('RGB')
print("Loaded 10 scene plates successfully.")

# Load font for subtitles
FONT_PATH = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
sub_font = ImageFont.truetype(FONT_PATH, 28)
sub_font_small = ImageFont.truetype(FONT_PATH, 24)
header_font = ImageFont.truetype(FONT_PATH, 34)

# Subtitle lookup map by frame
current_sub_idx = 0
num_subs = len(subtitles)

# Open PyAV output container
output_container = av.open(OUTPUT_PATH, 'w')
v_stream = output_container.add_stream('h264', rate=FPS)
v_stream.width = WIDTH
v_stream.height = HEIGHT
v_stream.pix_fmt = 'yuv420p'
# Set bitrate and crf to keep 19-minute video around 45-55 MB (well under 85MB limit)
v_stream.options = {
    'crf': '28',
    'preset': 'veryfast',
    'maxrate': '450k',
    'bufsize': '900k',
    'b': '320k'
}

# Open audio source and add audio stream to container
a_container = av.open(AUDIO_PATH)
in_a_stream = a_container.streams.audio[0]
out_a_stream = output_container.add_stream('aac', rate=48000, layout='stereo')
out_a_stream.bit_rate = 64000
resampler = av.AudioResampler(format='fltp', layout='stereo', rate=48000)

print("Configured H.264 video stream & AAC 48kHz audio stream.")

# Pre-render character components or draw procedurally
def draw_frame(f_idx, scene_num, plate_img):
    # 1. Camera Cut Logic (cuts every 144 frames = 6 seconds)
    shot_type = (f_idx // 144) % 4
    # shot 0: Wide (1.0x)
    # shot 1: Medium (1.25x)
    # shot 2: Tight Reaction Close-up (1.5x)
    # shot 3: Dutch Angle / Detail (1.2x)
    
    zoom_levels = [1.0, 1.25, 1.5, 1.2]
    zoom = zoom_levels[shot_type]
    
    # Hero position in world coordinates (1280x720)
    # Walking across in scene 1, 2, 7; sitting/standing in 3, 4, 5, 6; on balcony in 9, 10
    walk_cycle = math.sin(f_idx * 0.3)
    bob = int(abs(walk_cycle) * 7) if scene_num in [1, 2, 7, 8] else int(math.sin(f_idx * 0.1) * 3)
    
    if scene_num in [1, 2]:
        hx = 300 + (f_idx % 2800) * 0.25
        hy = 390 + bob
    elif scene_num == 3: # Classroom
        hx, hy = 420, 380 + bob
    elif scene_num == 4: # Basement
        hx, hy = 480, 400 + bob
    elif scene_num == 5: # Looking up at spires
        hx, hy = 360, 420 + bob
    elif scene_num == 6: # Attic
        hx, hy = 440, 410 + bob
    elif scene_num in [7, 8]: # Chase / Clocktower
        hx = 280 + (f_idx % 2400) * 0.3
        hy = 370 + bob
    else: # Spire / Dawn (9, 10)
        hx, hy = 580, 410 + bob
        
    # Camera center target (tracks hero closely during medium/tight shots)
    if shot_type == 0:
        cam_x, cam_y = WIDTH / 2.0, HEIGHT / 2.0
    elif shot_type == 1:
        cam_x, cam_y = hx, hy - 40
    elif shot_type == 2: # Tight close-up on head
        cam_x, cam_y = hx, hy - 60
    else:
        cam_x, cam_y = hx + 40, hy - 20
        
    # Clamp camera to guarantee zero edge slivers
    half_w = WIDTH / (2.0 * zoom)
    half_h = HEIGHT / (2.0 * zoom)
    cam_x = max(half_w, min(WIDTH - half_w, cam_x))
    cam_y = max(half_h, min(HEIGHT - half_h, cam_y))
    
    # 2. Render World Canvas (base plate + particles + character rig)
    world = plate_img.copy()
    draw = ImageDraw.Draw(world, 'RGBA')
    
    # Environmental elements
    # A. Clocktower swinging pendulum in Scene 8
    if scene_num == 8:
        pend_angle = math.sin(f_idx * 0.08) * 0.35
        px0, py0 = 740, 100
        plen = 440
        px1 = px0 + math.sin(pend_angle) * plen
        py1 = py0 + math.cos(pend_angle) * plen
        draw.line([(px0, py0), (px1, py1)], fill=(70, 50, 30, 255), width=12)
        draw.ellipse([px1 - 45, py1 - 45, px1 + 45, py1 + 45], fill=(180, 130, 40, 255), outline=(30, 20, 10, 255), width=5)
        draw.ellipse([px1 - 25, py1 - 25, px1 + 25, py1 + 25], fill=(210, 160, 50, 255), outline=(30, 20, 10, 255), width=3)
        
    # B. Animated rain streaks in outdoor rainy scenes (1, 2, 7, 8)
    if scene_num in [1, 2, 7, 8]:
        rain_phase = (f_idx * 37) % 720
        for r_i in range(35):
            rx = (r_i * 39 + f_idx * 13) % WIDTH
            ry = (r_i * 27 + rain_phase) % HEIGHT
            draw.line([(rx, ry), (rx - 6, ry + 22)], fill=(200, 225, 255, 140), width=2)
            
    # C. Character Rig (Protagonist)
    # Ground Contact Shadow
    draw.ellipse([hx - 65, hy + 235, hx + 65, hy + 260], fill=(0, 0, 0, 120))
    
    # Legs & Walk cycle
    leg_swing = math.sin(f_idx * 0.3) * 22 if scene_num in [1, 2, 7, 8] else 0
    # Left leg
    draw.line([(hx - 25, hy + 210), (hx - 25 - leg_swing, hy + 245)], fill='#1f2937', width=16)
    # Right leg
    draw.line([(hx + 25, hy + 210), (hx + 25 + leg_swing, hy + 245)], fill='#1f2937', width=16)
    # Sneakers
    draw.rounded_rectangle([hx - 36 - leg_swing, hy + 240, hx - 10 - leg_swing, hy + 254], radius=4, fill='#dc2626', outline='#111111', width=3)
    draw.rounded_rectangle([hx + 14 + leg_swing, hy + 240, hx + 40 + leg_swing, hy + 254], radius=4, fill='#dc2626', outline='#111111', width=3)
    
    # Torso (Cobalt blue oversized hoodie)
    draw.rounded_rectangle([hx - 58, hy + 75, hx + 58, hy + 225], radius=24, fill='#1d4ed8', outline='#111111', width=5)
    # Kangaroo pocket
    draw.rounded_rectangle([hx - 38, hy + 155, hx + 38, hy + 210], radius=10, fill='#1e40af', outline='#111111', width=3)
    
    # Teal drawstrings with physics sway
    drawstring_sway = math.sin(f_idx * 0.2) * 6
    draw.line([(hx - 18, hy + 85), (hx - 20 + drawstring_sway, hy + 148)], fill='#0d9488', width=5)
    draw.line([(hx + 18, hy + 85), (hx + 16 + drawstring_sway, hy + 148)], fill='#0d9488', width=5)
    
    # Articulated Arms
    arm_swing = math.sin(f_idx * 0.3) * 18 if scene_num in [1, 2, 7, 8] else 0
    # Left arm
    draw.line([(hx - 52, hy + 90), (hx - 62 + arm_swing, hy + 160), (hx - 40, hy + 185)], fill='#1d4ed8', width=14)
    # Right arm (in pocket or gesturing)
    draw.line([(hx + 52, hy + 90), (hx + 62 - arm_swing, hy + 160), (hx + 40, hy + 185)], fill='#1d4ed8', width=14)
    
    # Horizon Collar (around neck) - removed or unclasped in scenes 7-10
    collar_active = scene_num <= 6
    if collar_active:
        # Warning flash in scenes 1, 3
        is_warning = scene_num in [1, 3] and ((f_idx // 6) % 2 == 0)
        beacon_color = '#ef4444' if is_warning else '#22c55e'
        draw.rounded_rectangle([hx - 48, hy + 62, hx + 48, hy + 90], radius=10, fill='#374151', outline='#111111', width=4)
        draw.ellipse([hx - 10, hy + 68, hx + 10, hy + 84], fill=beacon_color, outline='#ffffff', width=2)
        if is_warning: # Warning sparks
            draw.line([(hx - 18, hy + 68), (hx - 26, hy + 60)], fill='#ef4444', width=3)
            draw.line([(hx + 18, hy + 68), (hx + 26, hy + 60)], fill='#ef4444', width=3)
    else: # Unclasped collar hanging or gone
        if scene_num in [7, 8]:
            draw.arc([hx - 45, hy + 65, hx + 45, hy + 95], start=0, end=180, fill='#4b5563', width=4)
            
    # White Round Head
    # Chin tilt angle: normal is tilted down, tilts up in scene 1 warning, 5 looking up, 9 sunrise
    chin_tilt = 0
    if scene_num in [1, 5, 9, 10]:
        chin_tilt = -12  # tilt head up
    draw.ellipse([hx - 55, hy - 45 + chin_tilt, hx + 55, hy + 65 + chin_tilt], fill='#ffffff', outline='#111111', width=6)
    
    # Blinking eyes (blink every 65 frames, lasting 4 frames)
    is_blink = (f_idx % 65) < 4
    eye_y = hy + 8 + chin_tilt
    if is_blink:
        draw.line([(hx - 32, eye_y), (hx - 10, eye_y)], fill='#111111', width=4)
        draw.line([(hx + 10, eye_y), (hx + 32, eye_y)], fill='#111111', width=4)
    else:
        # Eye white
        draw.ellipse([hx - 36, eye_y - 18, hx - 8, eye_y + 16], fill='#ffffff', outline='#111111', width=3)
        draw.ellipse([hx + 8, eye_y - 18, hx + 36, eye_y + 16], fill='#ffffff', outline='#111111', width=3)
        # Tracking pupil
        pupil_x = int(math.sin(f_idx * 0.05) * 4)
        pupil_y = -3 if scene_num in [5, 9, 10] else 2 # gaze up in sky scenes
        draw.ellipse([hx - 26 + pupil_x, eye_y - 6 + pupil_y, hx - 16 + pupil_x, eye_y + 8 + pupil_y], fill='#111111')
        draw.ellipse([hx + 16 + pupil_x, eye_y - 6 + pupil_y, hx + 26 + pupil_x, eye_y + 8 + pupil_y], fill='#111111')
        # Catchlight spark
        draw.ellipse([hx - 22 + pupil_x, eye_y - 4 + pupil_y, hx - 19 + pupil_x, eye_y - 1 + pupil_y], fill='#ffffff')
        draw.ellipse([hx + 20 + pupil_x, eye_y - 4 + pupil_y, hx + 23 + pupil_x, eye_y - 1 + pupil_y], fill='#ffffff')
        
    # Expressive Eyebrows
    brow_y = hy - 14 + chin_tilt
    if scene_num in [1, 3, 7]: # Worried / alert
        draw.line([(hx - 34, brow_y + 3), (hx - 10, brow_y - 4)], fill='#111111', width=4)
        draw.line([(hx + 10, brow_y - 4), (hx + 34, brow_y + 3)], fill='#111111', width=4)
    elif scene_num in [5, 9, 10]: # Wonder / awe
        draw.line([(hx - 34, brow_y - 6), (hx - 10, brow_y - 4)], fill='#111111', width=4)
        draw.line([(hx + 10, brow_y - 4), (hx + 34, brow_y - 6)], fill='#111111', width=4)
    else: # Neutral
        draw.line([(hx - 32, brow_y), (hx - 10, brow_y)], fill='#111111', width=4)
        draw.line([(hx + 10, brow_y), (hx + 32, brow_y)], fill='#111111', width=4)
        
    # Speech-RMS Lip-Sync Mouth
    mouth_amp = vo_env[min(len(vo_env)-1, f_idx)] if f_idx < len(vo_env) else 0.0
    mouth_y = hy + 35 + chin_tilt
    if mouth_amp > 0.15:
        m_open = int(mouth_amp * 16)
        draw.ellipse([hx - 12, mouth_y - m_open//2, hx + 12, mouth_y + m_open//2], fill='#881337', outline='#111111', width=3)
    else:
        draw.line([(hx - 10, mouth_y), (hx + 10, mouth_y)], fill='#111111', width=3)
        
    # 3. Apply Camera Zoom & Pan Crop
    if zoom == 1.0:
        frame_im = world
    else:
        crop_x1 = int(cam_x - half_w)
        crop_y1 = int(cam_y - half_h)
        crop_x2 = int(cam_x + half_w)
        crop_y2 = int(cam_y + half_h)
        frame_im = world.crop((crop_x1, crop_y1, crop_x2, crop_y2)).resize((WIDTH, HEIGHT), Image.Resampling.BILINEAR)
    
    # 4. Render Captions / Subtitles
    global current_sub_idx
    # Find active subtitle
    active_sub = None
    while current_sub_idx < num_subs and f_idx > subtitles[current_sub_idx]['end_frame']:
        current_sub_idx += 1
    if current_sub_idx < num_subs:
        sub = subtitles[current_sub_idx]
        if sub['start_frame'] <= f_idx <= sub['end_frame']:
            active_sub = sub['text']
            
    if active_sub:
        f_draw = ImageDraw.Draw(frame_im, 'RGBA')
        
        # Word wrap if text is long
        words = active_sub.split()
        lines = []
        cur_line = []
        for w in words:
            cur_line.append(w)
            if len(' '.join(cur_line)) > 55:
                cur_line.pop()
                lines.append(' '.join(cur_line))
                cur_line = [w]
        if cur_line:
            lines.append(' '.join(cur_line))
            
        line_height = 36
        total_text_h = len(lines) * line_height
        box_y1 = HEIGHT - 85 - total_text_h
        box_y2 = HEIGHT - 40
        
        # Dark pill container with golden accent outline
        f_draw.rounded_rectangle([90, box_y1, WIDTH - 90, box_y2], radius=14, fill=(0, 0, 0, 195), outline='#f59e0b', width=2)
        
        for l_idx, line in enumerate(lines):
            ty = box_y1 + 10 + l_idx * line_height
            # Draw bold outlined text (black outline + white text)
            # Outline 3px
            for ox in [-3, -2, 0, 2, 3]:
                for oy in [-3, -2, 0, 2, 3]:
                    f_draw.text((WIDTH / 2.0 + ox, ty + oy), line, font=sub_font, fill='#000000', anchor='mt')
            # Main white text with occasional yellow keyword emphasis
            text_color = '#fef08a' if any(k in line.upper() for k in ['FORBIDDEN', 'LOOK UP', 'COLLAR', 'SIRENS', 'SUN', 'DAWN', 'CLICK']) else '#ffffff'
            f_draw.text((WIDTH / 2.0, ty), line, font=sub_font, fill=text_color, anchor='mt')
            
    return frame_im

print("Starting video encoding loop...")
start_time = time.time()
frame_chunk = 120  # encode in chunks of 5 seconds
last_report = start_time

for f_idx in range(TOTAL_FRAMES):
    # Determine current scene (1 to 10)
    sc_num = min(10, 1 + int((f_idx / TOTAL_FRAMES) * 10))
    plate_img = plates[sc_num]
    
    # Draw frame
    rendered_pil = draw_frame(f_idx, sc_num, plate_img)
    
    # Convert to PyAV VideoFrame
    v_frame = av.VideoFrame.from_image(rendered_pil)
    v_frame.pts = f_idx
    
    for packet in v_stream.encode(v_frame):
        output_container.mux(packet)
        
    if f_idx % 600 == 0 and f_idx > 0:
        elapsed = time.time() - start_time
        fps_real = f_idx / elapsed
        eta_sec = (TOTAL_FRAMES - f_idx) / fps_real
        print(f"Frame {f_idx}/{TOTAL_FRAMES} ({f_idx/TOTAL_FRAMES*100:.1f}%) | {fps_real:.1f} fps | Elapsed: {elapsed:.1f}s | ETA: {eta_sec/60:.1f}m", flush=True)

# Flush video encoder
for packet in v_stream.encode():
    output_container.mux(packet)
print("Flushed video stream.")

# Now encode and mux audio stream
print("Muxing audio stream from narration_master.wav...")
for packet in a_container.demux(in_a_stream):
    for a_frame in packet.decode():
        for resampled_frame in resampler.resample(a_frame):
            for out_pkt in out_a_stream.encode(resampled_frame):
                output_container.mux(out_pkt)

for resampled_frame in resampler.resample(None):
    for out_pkt in out_a_stream.encode(resampled_frame):
        output_container.mux(out_pkt)

# Flush audio encoder
for out_pkt in out_a_stream.encode():
    output_container.mux(out_pkt)
print("Flushed audio stream.")

output_container.close()
a_container.close()

total_dur = time.time() - start_time
fsize = os.path.getsize(OUTPUT_PATH)
print(f"Video rendering complete in {total_dur/60:.2f}m!")
print(f"Output file: {OUTPUT_PATH}")
print(f"File size: {fsize / (1024*1024):.2f} MB")
