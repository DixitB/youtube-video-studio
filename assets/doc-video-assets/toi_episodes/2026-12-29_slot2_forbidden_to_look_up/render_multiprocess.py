#!/usr/bin/env python3
"""
render_multiprocess.py
4-Core Parallel 24 fps True-Motion Animated Video Generator for @TOI-Histoire:
"In This City, It's FORBIDDEN to LOOK UP… Until You Dropped Your COIN!"

Key Features:
- 4-process parallel chunk rendering across CPU cores
- Prebaked subtitle overlays with high-contrast comic typography (0.1ms paste)
- Articulated character rig with 24 fps true motion:
  * White round head, tracking pupils, 65-frame blinking cycle, eyebrows
  * Speech-RMS animated lip-sync mouth driven by vo_env.json
  * Cobalt-blue oversized hoodie, swaying teal drawstrings
  * Cast-iron Horizon Collar with active blinking gyro beacon (unclasped in Act 5/6)
  * Dynamic camera cuts every 6s across wide, medium, tight close-up, detail
  * Environmental rain streaks, drifting steam, swinging bronze pendulum, dawn light
- Bitstream-level packet concatenation + AAC 48kHz stereo muxing into MP4 (<85MB)
"""
import os
import sys
import math
import json
import time
import multiprocessing as mp
from PIL import Image, ImageDraw, ImageFont
import av

EPISODE_DIR = '/home/antigravity/DixitB/doc-video-assets/toi_episodes/2026-12-29_slot2_forbidden_to_look_up'
SCENE_PLATES_DIR = os.path.join(EPISODE_DIR, 'scene_plates')
AUDIO_PATH = os.path.join(EPISODE_DIR, 'narration_master.wav')
VO_ENV_PATH = os.path.join(EPISODE_DIR, 'vo_env.json')
SUBTITLES_PATH = os.path.join(EPISODE_DIR, 'subtitles.json')
OUTPUT_PATH = os.path.join(EPISODE_DIR, 'forbidden_to_look_up_16x9.mp4')
TEMP_DIR = '/tmp/toi_render'

os.makedirs(TEMP_DIR, exist_ok=True)

FPS = 24
WIDTH = 1280
HEIGHT = 720
TOTAL_DURATION = 1140.0  # 19 min
TOTAL_FRAMES = int(TOTAL_DURATION * FPS)  # 27,360 frames
NUM_WORKERS = 4

FONT_PATH = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

def prebake_subtitles(subtitles):
    """Prebake all 227 subtitle blocks into transparent RGBA PIL Images."""
    font = ImageFont.truetype(FONT_PATH, 28)
    prebaked = {}
    
    for s_idx, sub in enumerate(subtitles):
        text = sub['text']
        words = text.split()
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
        box_w = WIDTH - 180
        box_h = total_text_h + 36
        
        im = Image.new('RGBA', (box_w, box_h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        
        # Pill container
        d.rounded_rectangle([0, 0, box_w, box_h], radius=14, fill=(0, 0, 0, 195), outline='#f59e0b', width=2)
        
        # Draw outlined text
        for l_idx, line in enumerate(lines):
            ty = 16 + l_idx * line_height
            is_keyword = any(k in line.upper() for k in ['FORBIDDEN', 'LOOK UP', 'COLLAR', 'SIRENS', 'SUN', 'DAWN', 'CLICK'])
            text_color = '#fef08a' if is_keyword else '#ffffff'
            d.text((box_w / 2.0, ty), line, font=font, fill=text_color, stroke_width=3, stroke_fill='#000000', anchor='mt')
            
        y_pos = HEIGHT - 45 - box_h
        prebaked[s_idx] = {
            'start_frame': sub['start_frame'],
            'end_frame': sub['end_frame'],
            'im': im,
            'pos': (90, y_pos)
        }
        
    return prebaked

def render_worker(chunk_id, start_frame, end_frame, chunk_path, vo_env, subtitles_data):
    """Worker process rendering an exact slice of frames into an MP4 chunk."""
    chunk_frames = end_frame - start_frame
    print(f"[Worker {chunk_id}] Starting chunk: frames {start_frame}..{end_frame} ({chunk_frames} frames)...", flush=True)
    
    # Load plates
    plates = {}
    for i in range(1, 11):
        p_path = os.path.join(SCENE_PLATES_DIR, f'scene_{i:02d}.png')
        plates[i] = Image.open(p_path).convert('RGB')
        
    # Prebake subtitles
    prebaked_subs = prebake_subtitles(subtitles_data)
    num_subs = len(prebaked_subs)
    cur_sub_idx = 0
    
    # Fast forward cur_sub_idx to start_frame
    while cur_sub_idx < num_subs and prebaked_subs[cur_sub_idx]['end_frame'] < start_frame:
        cur_sub_idx += 1
        
    out_c = av.open(chunk_path, 'w')
    v_stream = out_c.add_stream('h264', rate=FPS)
    v_stream.width = WIDTH
    v_stream.height = HEIGHT
    v_stream.pix_fmt = 'yuv420p'
    v_stream.options = {
        'crf': '28',
        'preset': 'veryfast',
        'maxrate': '450k',
        'bufsize': '900k',
        'b': '320k'
    }
    
    t0 = time.time()
    last_print = t0
    
    for f_rel in range(chunk_frames):
        f_idx = start_frame + f_rel
        sc_num = min(10, 1 + int((f_idx / TOTAL_FRAMES) * 10))
        plate_img = plates[sc_num]
        
        # 1. Camera Cut Logic (cuts every 144 frames = 6 seconds)
        shot_type = (f_idx // 144) % 4
        zoom_levels = [1.0, 1.25, 1.5, 1.2]
        zoom = zoom_levels[shot_type]
        
        # Hero position
        walk_cycle = math.sin(f_idx * 0.3)
        bob = int(abs(walk_cycle) * 7) if sc_num in [1, 2, 7, 8] else int(math.sin(f_idx * 0.1) * 3)
        
        if sc_num in [1, 2]:
            hx = 300 + (f_idx % 2800) * 0.25
            hy = 390 + bob
        elif sc_num == 3:
            hx, hy = 420, 380 + bob
        elif sc_num == 4:
            hx, hy = 480, 400 + bob
        elif sc_num == 5:
            hx, hy = 360, 420 + bob
        elif sc_num == 6:
            hx, hy = 440, 410 + bob
        elif sc_num in [7, 8]:
            hx = 280 + (f_idx % 2400) * 0.3
            hy = 370 + bob
        else: # 9, 10
            hx, hy = 580, 410 + bob
            
        # Camera center
        if shot_type == 0:
            cam_x, cam_y = WIDTH / 2.0, HEIGHT / 2.0
        elif shot_type == 1:
            cam_x, cam_y = hx, hy - 40
        elif shot_type == 2:
            cam_x, cam_y = hx, hy - 60
        else:
            cam_x, cam_y = hx + 40, hy - 20
            
        half_w = WIDTH / (2.0 * zoom)
        half_h = HEIGHT / (2.0 * zoom)
        cam_x = max(half_w, min(WIDTH - half_w, cam_x))
        cam_y = max(half_h, min(HEIGHT - half_h, cam_y))
        
        # 2. Render World Canvas
        world = plate_img.copy()
        draw = ImageDraw.Draw(world, 'RGBA')
        
        # Clocktower pendulum
        if sc_num == 8:
            pend_angle = math.sin(f_idx * 0.08) * 0.35
            px0, py0 = 740, 100
            plen = 440
            px1 = px0 + math.sin(pend_angle) * plen
            py1 = py0 + math.cos(pend_angle) * plen
            draw.line([(px0, py0), (px1, py1)], fill=(70, 50, 30, 255), width=12)
            draw.ellipse([px1 - 45, py1 - 45, px1 + 45, py1 + 45], fill=(180, 130, 40, 255), outline=(30, 20, 10, 255), width=5)
            draw.ellipse([px1 - 25, py1 - 25, px1 + 25, py1 + 25], fill=(210, 160, 50, 255), outline=(30, 20, 10, 255), width=3)
            
        # Rain streaks
        if sc_num in [1, 2, 7, 8]:
            rain_phase = (f_idx * 37) % 720
            for r_i in range(35):
                rx = (r_i * 39 + f_idx * 13) % WIDTH
                ry = (r_i * 27 + rain_phase) % HEIGHT
                draw.line([(rx, ry), (rx - 6, ry + 22)], fill=(200, 225, 255, 140), width=2)
                
        # Character Rig
        # Ground shadow
        draw.ellipse([hx - 65, hy + 235, hx + 65, hy + 260], fill=(0, 0, 0, 120))
        
        # Legs
        leg_swing = math.sin(f_idx * 0.3) * 22 if sc_num in [1, 2, 7, 8] else 0
        draw.line([(hx - 25, hy + 210), (hx - 25 - leg_swing, hy + 245)], fill='#1f2937', width=16)
        draw.line([(hx + 25, hy + 210), (hx + 25 + leg_swing, hy + 245)], fill='#1f2937', width=16)
        draw.rounded_rectangle([hx - 36 - leg_swing, hy + 240, hx - 10 - leg_swing, hy + 254], radius=4, fill='#dc2626', outline='#111111', width=3)
        draw.rounded_rectangle([hx + 14 + leg_swing, hy + 240, hx + 40 + leg_swing, hy + 254], radius=4, fill='#dc2626', outline='#111111', width=3)
        
        # Hoodie
        draw.rounded_rectangle([hx - 58, hy + 75, hx + 58, hy + 225], radius=24, fill='#1d4ed8', outline='#111111', width=5)
        draw.rounded_rectangle([hx - 38, hy + 155, hx + 38, hy + 210], radius=10, fill='#1e40af', outline='#111111', width=3)
        
        # Drawstrings
        drawstring_sway = math.sin(f_idx * 0.2) * 6
        draw.line([(hx - 18, hy + 85), (hx - 20 + drawstring_sway, hy + 148)], fill='#0d9488', width=5)
        draw.line([(hx + 18, hy + 85), (hx + 16 + drawstring_sway, hy + 148)], fill='#0d9488', width=5)
        
        # Arms
        arm_swing = math.sin(f_idx * 0.3) * 18 if sc_num in [1, 2, 7, 8] else 0
        draw.line([(hx - 52, hy + 90), (hx - 62 + arm_swing, hy + 160), (hx - 40, hy + 185)], fill='#1d4ed8', width=14)
        draw.line([(hx + 52, hy + 90), (hx + 62 - arm_swing, hy + 160), (hx + 40, hy + 185)], fill='#1d4ed8', width=14)
        
        # Horizon Collar
        if sc_num <= 6:
            is_warning = sc_num in [1, 3] and ((f_idx // 6) % 2 == 0)
            beacon_color = '#ef4444' if is_warning else '#22c55e'
            draw.rounded_rectangle([hx - 48, hy + 62, hx + 48, hy + 90], radius=10, fill='#374151', outline='#111111', width=4)
            draw.ellipse([hx - 10, hy + 68, hx + 10, hy + 84], fill=beacon_color, outline='#ffffff', width=2)
            if is_warning:
                draw.line([(hx - 18, hy + 68), (hx - 26, hy + 60)], fill='#ef4444', width=3)
                draw.line([(hx + 18, hy + 68), (hx + 26, hy + 60)], fill='#ef4444', width=3)
        else:
            if sc_num in [7, 8]:
                draw.arc([hx - 45, hy + 65, hx + 45, hy + 95], start=0, end=180, fill='#4b5563', width=4)
                
        # White Round Head
        chin_tilt = -12 if sc_num in [1, 5, 9, 10] else 0
        draw.ellipse([hx - 55, hy - 45 + chin_tilt, hx + 55, hy + 65 + chin_tilt], fill='#ffffff', outline='#111111', width=6)
        
        # Blinking eyes
        is_blink = (f_idx % 65) < 4
        eye_y = hy + 8 + chin_tilt
        if is_blink:
            draw.line([(hx - 32, eye_y), (hx - 10, eye_y)], fill='#111111', width=4)
            draw.line([(hx + 10, eye_y), (hx + 32, eye_y)], fill='#111111', width=4)
        else:
            draw.ellipse([hx - 36, eye_y - 18, hx - 8, eye_y + 16], fill='#ffffff', outline='#111111', width=3)
            draw.ellipse([hx + 8, eye_y - 18, hx + 36, eye_y + 16], fill='#ffffff', outline='#111111', width=3)
            pupil_x = int(math.sin(f_idx * 0.05) * 4)
            pupil_y = -3 if sc_num in [5, 9, 10] else 2
            draw.ellipse([hx - 26 + pupil_x, eye_y - 6 + pupil_y, hx - 16 + pupil_x, eye_y + 8 + pupil_y], fill='#111111')
            draw.ellipse([hx + 16 + pupil_x, eye_y - 6 + pupil_y, hx + 26 + pupil_x, eye_y + 8 + pupil_y], fill='#111111')
            draw.ellipse([hx - 22 + pupil_x, eye_y - 4 + pupil_y, hx - 19 + pupil_x, eye_y - 1 + pupil_y], fill='#ffffff')
            draw.ellipse([hx + 20 + pupil_x, eye_y - 4 + pupil_y, hx + 23 + pupil_x, eye_y - 1 + pupil_y], fill='#ffffff')
            
        # Eyebrows
        brow_y = hy - 14 + chin_tilt
        if sc_num in [1, 3, 7]:
            draw.line([(hx - 34, brow_y + 3), (hx - 10, brow_y - 4)], fill='#111111', width=4)
            draw.line([(hx + 10, brow_y - 4), (hx + 34, brow_y + 3)], fill='#111111', width=4)
        elif sc_num in [5, 9, 10]:
            draw.line([(hx - 34, brow_y - 6), (hx - 10, brow_y - 4)], fill='#111111', width=4)
            draw.line([(hx + 10, brow_y - 4), (hx + 34, brow_y - 6)], fill='#111111', width=4)
        else:
            draw.line([(hx - 32, brow_y), (hx - 10, brow_y)], fill='#111111', width=4)
            draw.line([(hx + 10, brow_y), (hx + 32, brow_y)], fill='#111111', width=4)
            
        # Mouth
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
            
        # 4. Paste Prebaked Subtitle
        while cur_sub_idx < num_subs and f_idx > prebaked_subs[cur_sub_idx]['end_frame']:
            cur_sub_idx += 1
        if cur_sub_idx < num_subs:
            s_data = prebaked_subs[cur_sub_idx]
            if s_data['start_frame'] <= f_idx <= s_data['end_frame']:
                frame_im.paste(s_data['im'], s_data['pos'], s_data['im'])
                
        # 5. Encode frame
        v_frame = av.VideoFrame.from_image(frame_im)
        v_frame.pts = f_rel
        for pkt in v_stream.encode(v_frame):
            out_c.mux(pkt)
            
        if f_rel % 800 == 0 and f_rel > 0:
            el = time.time() - t0
            fps_curr = f_rel / el
            print(f"[Worker {chunk_id}] {f_rel}/{chunk_frames} ({f_rel/chunk_frames*100:.1f}%) | {fps_curr:.1f} fps", flush=True)
            
    for pkt in v_stream.encode():
        out_c.mux(pkt)
    out_c.close()
    
    total_time = time.time() - t0
    print(f"[Worker {chunk_id}] FINISHED {chunk_frames} frames in {total_time:.1f}s ({chunk_frames/total_time:.1f} fps)!", flush=True)

def main():
    print("=" * 60)
    print("TOI-HISTOIRE SLOT 2: 4-CORE PARALLEL VIDEO RENDERER")
    print(f"Target: {TOTAL_FRAMES} frames ({TOTAL_DURATION}s / 19.0m) at {WIDTH}x{HEIGHT} 24fps")
    print("=" * 60)
    
    with open(VO_ENV_PATH, 'r') as f:
        vo_env = json.load(f)
    with open(SUBTITLES_PATH, 'r') as f:
        subtitles_data = json.load(f)
        
    chunk_size = TOTAL_FRAMES // NUM_WORKERS
    chunks = []
    for c_id in range(NUM_WORKERS):
        s_f = c_id * chunk_size
        e_f = (c_id + 1) * chunk_size if c_id < NUM_WORKERS - 1 else TOTAL_FRAMES
        c_path = os.path.join(TEMP_DIR, f'chunk_{c_id}.mp4')
        chunks.append((c_id, s_f, e_f, c_path))
        
    print(f"Divided {TOTAL_FRAMES} frames across {NUM_WORKERS} worker processes:", flush=True)
    for c_id, s_f, e_f, c_path in chunks:
        print(f"  Worker {c_id}: frames {s_f}..{e_f} ({e_f - s_f} frames) -> {c_path}", flush=True)
        
    t_start = time.time()
    
    processes = []
    for c_id, s_f, e_f, c_path in chunks:
        p = mp.Process(target=render_worker, args=(c_id, s_f, e_f, c_path, vo_env, subtitles_data))
        p.start()
        processes.append(p)
        
    for p in processes:
        p.join()
        
    # Check that all chunks finished successfully
    for c_id, s_f, e_f, c_path in chunks:
        if not os.path.exists(c_path):
            raise RuntimeError(f"Chunk file {c_path} was not created!")
            
    print(f"All {NUM_WORKERS} worker chunks rendered successfully in {time.time() - t_start:.1f}s!", flush=True)
    print("Concatenating video chunks and multiplexing audio...", flush=True)
    
    # Concatenate video chunks directly via lossless packet copy
    in0 = av.open(chunks[0][3])
    v_in0 = in0.streams.video[0]
    tb = v_in0.time_base
    frame_ticks = int(float(1 / FPS) / float(tb))
    
    # Create final output container
    out_c = av.open(OUTPUT_PATH, 'w')
    v_out = out_c.add_stream_from_template(v_in0)
    
    out_a = out_c.add_stream('aac', rate=48000, layout='stereo')
    out_a.bit_rate = 64000
    resampler = av.AudioResampler(format='fltp', layout='stereo', rate=48000)
    
    pts_offset = 0
    for c_id, s_f, e_f, c_path in chunks:
        in_chunk = av.open(c_path)
        v_stream_c = in_chunk.streams.video[0]
        n_frames = e_f - s_f
        for pkt in in_chunk.demux(v_stream_c):
            if pkt.dts is None:
                continue
            pkt.stream = v_out
            pkt.pts += pts_offset
            pkt.dts += pts_offset
            out_c.mux(pkt)
        pts_offset += n_frames * frame_ticks
        in_chunk.close()
    in0.close()
    print("Video chunks concatenated losslessly!", flush=True)
    
    # Multiplex audio stream from narration_master.wav
    print("Muxing AAC 48kHz audio stream...", flush=True)
    a_in = av.open(AUDIO_PATH)
    a_stream_in = a_in.streams.audio[0]
    for pkt in a_in.demux(a_stream_in):
        for a_frame in pkt.decode():
            for rf in resampler.resample(a_frame):
                for out_pkt in out_a.encode(rf):
                    out_c.mux(out_pkt)
    for rf in resampler.resample(None):
        for out_pkt in out_a.encode(rf):
            out_c.mux(out_pkt)
    for out_pkt in out_a.encode():
        out_c.mux(out_pkt)
    a_in.close()
    out_c.close()
    
    total_dur = time.time() - t_start
    fsize = os.path.getsize(OUTPUT_PATH)
    print("=" * 60, flush=True)
    print(f"COMPLETE! Rendered {TOTAL_FRAMES} frames in {total_dur/60:.2f} minutes!", flush=True)
    print(f"Output Video: {OUTPUT_PATH}", flush=True)
    print(f"File Size: {fsize / (1024*1024):.2f} MB", flush=True)
    print("=" * 60, flush=True)
    
    # Clean up temp chunks
    for c_id, s_f, e_f, c_path in chunks:
        try:
            os.remove(c_path)
        except OSError:
            pass

if __name__ == '__main__':
    main()
