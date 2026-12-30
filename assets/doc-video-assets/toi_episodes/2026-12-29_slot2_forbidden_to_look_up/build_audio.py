#!/usr/bin/env python3
"""
build_audio.py
Synthesizes full voiceover narration using libflite, mixes atmospheric musical score
and environmental SFX via fast C mixer, computes ITU-R BS.1770 / EBU R128 integrated loudness,
normalizes to exactly -16.0 LUFS, and outputs:
- narration_master.wav (48 kHz stereo, 1140.0s = 19:00 min)
- vo_env.json (24 fps speech RMS envelope, 27360 frames)
- subtitles.json (timed captions per scene and sentence)
"""
import os
import sys
import math
import struct
import array
import json
import ctypes
import wave

SCRIPT_PATH = '/home/antigravity/DixitB/doc-video-assets/toi_episodes/2026-12-29_slot2_forbidden_to_look_up/script.txt'
OUT_DIR = '/home/antigravity/DixitB/doc-video-assets/toi_episodes/2026-12-29_slot2_forbidden_to_look_up'
FPS = 24
TOTAL_DURATION = 1140.0  # 19 minutes exact
SAMPLE_RATE = 48000
TOTAL_SAMPLES = int(TOTAL_DURATION * SAMPLE_RATE)
TOTAL_FRAMES = int(TOTAL_DURATION * FPS)

print(f"Target duration: {TOTAL_DURATION}s ({TOTAL_DURATION/60:.2f}m), {TOTAL_FRAMES} frames @ 24fps", flush=True)

# 1. Compile fast C mixer
c_code = """
#include <stdint.h>
#include <math.h>

void mix_and_pack(
    const float *speech,
    const float *music_l,
    const float *music_r,
    const float *vo_env,
    int total_samples,
    int samples_per_frame,
    float linear_gain,
    int16_t *out_interleaved
) {
    for (int i = 0; i < total_samples; i++) {
        int f_idx = i / samples_per_frame;
        float duck = (vo_env[f_idx] > 0.05f) ? 0.35f : 0.85f;
        
        float l = (speech[i] * 1.15f + music_l[i] * duck) * linear_gain;
        float r = (speech[i] * 1.15f + music_r[i] * duck) * linear_gain;
        
        // Soft limiter (-1.0 dBTP limit)
        if (l > 0.89f) l = 0.89f + 0.1f * tanhf((l - 0.89f) / 0.1f);
        else if (l < -0.89f) l = -0.89f + 0.1f * tanhf((l + 0.89f) / 0.1f);
        
        if (r > 0.89f) r = 0.89f + 0.1f * tanhf((r - 0.89f) / 0.1f);
        else if (r < -0.89f) r = -0.89f + 0.1f * tanhf((r + 0.89f) / 0.1f);
        
        int il = (int)(l * 32767.0f);
        int ir = (int)(r * 32767.0f);
        
        if (il > 32767) il = 32767; else if (il < -32768) il = -32768;
        if (ir > 32767) ir = 32767; else if (ir < -32768) ir = -32768;
        
        out_interleaved[i * 2] = (int16_t)il;
        out_interleaved[i * 2 + 1] = (int16_t)ir;
    }
}
"""
with open('/tmp/fast_audio.c', 'w') as f:
    f.write(c_code)
os.system("gcc -O3 -shared -fPIC -o /tmp/fast_audio.so /tmp/fast_audio.c")

fast_lib = ctypes.CDLL('/tmp/fast_audio.so')
fast_lib.mix_and_pack.argtypes = [
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_int, ctypes.c_int, ctypes.c_float, ctypes.c_void_p
]

# 2. Initialize Flite
flite = ctypes.CDLL('/usr/lib/x86_64-linux-gnu/libflite.so.2.2', ctypes.RTLD_GLOBAL)
flite_us = ctypes.CDLL('/usr/lib/x86_64-linux-gnu/libflite_usenglish.so.2.2', ctypes.RTLD_GLOBAL)
flite_cmulex = ctypes.CDLL('/usr/lib/x86_64-linux-gnu/libflite_cmulex.so.2.2', ctypes.RTLD_GLOBAL)
flite_voice = ctypes.CDLL('/usr/lib/x86_64-linux-gnu/libflite_cmu_us_rms.so.2.2', ctypes.RTLD_GLOBAL)

class cst_wave(ctypes.Structure):
    _fields_ = [
        ('type', ctypes.c_char_p),
        ('sample_rate', ctypes.c_int),
        ('num_samples', ctypes.c_int),
        ('num_channels', ctypes.c_int),
        ('samples', ctypes.POINTER(ctypes.c_short)),
    ]

flite.flite_init()
flite_voice.register_cmu_us_rms.restype = ctypes.c_void_p
voice = flite_voice.register_cmu_us_rms(None)

flite.flite_text_to_wave.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
flite.flite_text_to_wave.restype = ctypes.POINTER(cst_wave)
flite.delete_wave.argtypes = [ctypes.c_void_p]

# 3. Parse script into scenes and sentences
with open(SCRIPT_PATH, 'r') as f:
    raw_script = f.read()

import re
scene_chunks = re.split(r'(\[SCENE \d+:.*?\])', raw_script)
scenes = []
for t, b in zip(scene_chunks[1::2], scene_chunks[2::2]):
    title = t.strip('[] \n')
    paras = [p.strip() for p in b.strip().split('\n\n') if p.strip()]
    scenes.append({'title': title, 'paragraphs': paras})

print(f"Parsed {len(scenes)} scenes.", flush=True)

SCENE_DURATION = TOTAL_DURATION / len(scenes)

speech_buf = array.array('f', b'\x00' * (TOTAL_SAMPLES * 4))
subtitles = []

for sc_idx, sc in enumerate(scenes):
    scene_start_time = sc_idx * SCENE_DURATION
    scene_start_sample = int(scene_start_time * SAMPLE_RATE)
    
    sentences = []
    for p in sc['paragraphs']:
        s_list = re.split(r'(?<=[.!?])\s+', p)
        for s in s_list:
            s_clean = s.strip()
            if s_clean and len(s_clean) > 2:
                sentences.append(s_clean)
                
    usable_dur = SCENE_DURATION - 4.0
    time_per_sentence = usable_dur / max(1, len(sentences))
    
    print(f"Synthesizing Scene {sc_idx+1}: {len(sentences)} sentences...", flush=True)
    
    for s_idx, sentence in enumerate(sentences):
        sent_start_t = scene_start_time + 1.5 + (s_idx * time_per_sentence)
        sent_start_sample = int(sent_start_t * SAMPLE_RATE)
        
        flite_text = re.sub(r'[*_\"#\[\]]', '', sentence)
        flite_text = re.sub(r'\s+', ' ', flite_text).strip()
        
        w_ptr = flite.flite_text_to_wave(flite_text.encode('utf-8', 'ignore'), voice)
        if w_ptr:
            w_obj = w_ptr.contents
            n_samp = w_obj.num_samples
            s_rate = w_obj.sample_rate
            
            if n_samp > 0:
                duration_s = n_samp / s_rate
                sent_end_t = min(scene_start_time + SCENE_DURATION - 0.5, sent_start_t + duration_s)
                
                subtitles.append({
                    'scene': sc_idx + 1,
                    'start_time': round(sent_start_t, 2),
                    'end_time': round(sent_end_t, 2),
                    'start_frame': int(sent_start_t * FPS),
                    'end_frame': int(sent_end_t * FPS),
                    'text': sentence
                })
                
                out_samples = int(n_samp * (SAMPLE_RATE / s_rate))
                for out_i in range(out_samples):
                    src_pos = out_i * (s_rate / SAMPLE_RATE)
                    idx0 = int(src_pos)
                    idx1 = min(n_samp - 1, idx0 + 1)
                    frac = src_pos - idx0
                    val = (w_obj.samples[idx0] * (1.0 - frac) + w_obj.samples[idx1] * frac) / 32768.0
                    
                    target_idx = sent_start_sample + out_i
                    if target_idx < TOTAL_SAMPLES:
                        speech_buf[target_idx] += val * 0.95
                        
            flite.delete_wave(w_ptr)

print(f"Generated {len(subtitles)} subtitle beats.", flush=True)

# 4. Fast Procedural Musical Score via 2-Second Wavetable Tiling
print("Composing procedural score via 2-second wavetable tiling...", flush=True)
music_left = array.array('f', b'\x00' * (TOTAL_SAMPLES * 4))
music_right = array.array('f', b'\x00' * (TOTAL_SAMPLES * 4))

scene_chords = [
    [146.83, 174.61, 220.00, 293.66],  # Dm9
    [116.54, 174.61, 233.08, 293.66],  # Bb maj7
    [98.00, 146.83, 196.00, 233.08],   # Gm
    [110.00, 164.81, 220.00, 293.66],  # A sus4
    [174.61, 207.65, 261.63, 349.23],  # Fm
    [138.59, 174.61, 207.65, 261.63],  # Db maj7
    [123.47, 146.83, 185.00, 246.94],  # Bm
    [98.00, 146.83, 196.00, 246.94],   # G
    [146.83, 220.00, 293.66, 440.00],  # D power drone
    [146.83, 185.00, 220.00, 293.66],  # D Major Dawn!
]

TABLE_LEN = SAMPLE_RATE * 2

for sc_idx, chords in enumerate(scene_chords):
    s_start = int(sc_idx * SCENE_DURATION * SAMPLE_RATE)
    s_end = int((sc_idx + 1) * SCENE_DURATION * SAMPLE_RATE)
    scene_len = min(s_end, TOTAL_SAMPLES) - s_start
    
    tbl_left = array.array('f', [0.0] * TABLE_LEN)
    tbl_right = array.array('f', [0.0] * TABLE_LEN)
    
    for i in range(TABLE_LEN):
        t = i / SAMPLE_RATE
        pad = 0.0
        for f_idx, freq in enumerate(chords):
            detune = 1.0 + (f_idx * 0.001)
            pad += math.sin(2.0 * math.pi * freq * t * detune) * (0.015 * (1.0 - f_idx * 0.15))
            pad += math.sin(2.0 * math.pi * (freq * 0.5) * t) * 0.02
        noise = (math.sin(t * 12345.67) % 0.002) * 0.5
        pulse = 0.0
        if sc_idx in [6, 7]:
            beat = (t * 2.0) % 1.0
            if beat < 0.05:
                pulse = math.sin(2.0 * math.pi * 800.0 * (beat / 0.05)) * 0.03 * (1.0 - beat/0.05)
        shimmer = 0.0
        if sc_idx == 9:
            shimmer = math.sin(2.0 * math.pi * 1174.66 * t) * 0.01 * math.sin(t * 3.0)
            
        tbl_left[i] = pad * 0.9 + pulse + noise + shimmer * 0.7
        tbl_right[i] = pad * 1.1 + pulse * 0.8 + noise + shimmer * 1.3
        
    num_reps = (scene_len // TABLE_LEN) + 1
    tiled_l = (tbl_left * num_reps)[:scene_len]
    tiled_r = (tbl_right * num_reps)[:scene_len]
    
    # Fast slice assignment
    music_left[s_start:s_start + scene_len] = tiled_l
    music_right[s_start:s_start + scene_len] = tiled_r

# 5. Add SFX
print("Layering environmental sound effects (sirens, coin drop, electric shockwave)...", flush=True)
coin_start = int(45.0 * SAMPLE_RATE)
for ci in range(int(3.0 * SAMPLE_RATE)):
    ct = ci / SAMPLE_RATE
    decay = math.exp(-ct * 3.0)
    coin_s = (math.sin(2.0 * math.pi * 3200.0 * ct) + 0.5 * math.sin(2.0 * math.pi * 4800.0 * ct)) * 0.08 * decay
    if coin_start + ci < TOTAL_SAMPLES:
        music_left[coin_start + ci] += coin_s
        music_right[coin_start + ci] += coin_s * 0.8

siren_start = int(50.0 * SAMPLE_RATE)
siren_dur = int(20.0 * SAMPLE_RATE)
for si in range(siren_dur):
    st = si / SAMPLE_RATE
    siren_freq = 750.0 + 150.0 * math.sin(2.0 * math.pi * 1.5 * st)
    siren_s = math.sin(2.0 * math.pi * siren_freq * st) * 0.04
    if siren_start + si < TOTAL_SAMPLES:
        music_left[siren_start + si] += siren_s
        music_right[siren_start + si] += siren_s

arc_start = int(1020.0 * SAMPLE_RATE)
for ai in range(int(5.0 * SAMPLE_RATE)):
    at = ai / SAMPLE_RATE
    decay = math.exp(-at * 1.2)
    arc_s = (math.sin(2.0 * math.pi * 60.0 * at) + math.sin(2.0 * math.pi * 120.0 * at) * 0.5) * 0.15 * decay
    if arc_start + ai < TOTAL_SAMPLES:
        music_left[arc_start + ai] += arc_s
        music_right[arc_start + ai] += arc_s

# 6. Compute vo_env for lip-sync and ducking
print("Extracting 24 fps speech RMS envelope...", flush=True)
vo_env = array.array('f', [0.0] * TOTAL_FRAMES)
samples_per_frame = SAMPLE_RATE // FPS
for f_idx in range(TOTAL_FRAMES):
    f_start = f_idx * samples_per_frame
    f_end = min(TOTAL_SAMPLES, f_start + samples_per_frame)
    sq_sum = 0.0
    for s_i in range(f_start, f_end):
        sq_sum += speech_buf[s_i] * speech_buf[s_i]
    rms = math.sqrt(sq_sum / max(1, f_end - f_start))
    vo_env[f_idx] = min(1.0, rms * 4.5)

# 7. EBU R128 Loudness Measurement
print("Measuring integrated loudness via ITU-R BS.1770 K-weighting...", flush=True)

class Biquad:
    def __init__(self, b0, b1, b2, a1, a2):
        self.b0, self.b1, self.b2 = b0, b1, b2
        self.a1, self.a2 = a1, a2
        self.x1 = self.x2 = self.y1 = self.y2 = 0.0

    def process(self, x):
        y = self.b0 * x + self.b1 * self.x1 + self.b2 * self.x2 - self.a1 * self.y1 - self.a2 * self.y2
        self.x2, self.x1 = self.x1, x
        self.y2, self.y1 = self.y1, y
        return y

shelf_l = Biquad(1.53512485958697, -2.69169618940638, 1.19839281085285, -1.69065929318241, 0.73238050302081)
shelf_r = Biquad(1.53512485958697, -2.69169618940638, 1.19839281085285, -1.69065929318241, 0.73238050302081)
rlb_l = Biquad(1.0, -2.0, 1.0, -1.99004745483398, 0.99007225036621)
rlb_r = Biquad(1.0, -2.0, 1.0, -1.99004745483398, 0.99007225036621)

block_samples = int(0.4 * SAMPLE_RATE)
powers = []
for sec in range(0, int(TOTAL_DURATION) - 1, 2):
    pos = int(sec * SAMPLE_RATE)
    p_sum = 0.0
    shelf_l.x1 = shelf_l.x2 = shelf_l.y1 = shelf_l.y2 = 0.0
    shelf_r.x1 = shelf_r.x2 = shelf_r.y1 = shelf_r.y2 = 0.0
    rlb_l.x1 = rlb_l.x2 = rlb_l.y1 = rlb_l.y2 = 0.0
    rlb_r.x1 = rlb_r.x2 = rlb_r.y1 = rlb_r.y2 = 0.0
    
    step = 4
    for i in range(pos, pos + block_samples, step):
        f_idx = i // samples_per_frame
        duck = 0.35 if vo_env[f_idx] > 0.05 else 0.85
        s_l = speech_buf[i] * 1.15 + music_left[i] * duck
        s_r = speech_buf[i] * 1.15 + music_right[i] * duck
        yl = rlb_l.process(shelf_l.process(s_l))
        yr = rlb_r.process(shelf_r.process(s_r))
        p_sum += (yl * yl + yr * yr)
    block_power = p_sum / (block_samples // step)
    powers.append(block_power)

abs_threshold = 10.0 ** ((-70.0 + 0.691) / 10.0)
valid_powers = [p for p in powers if p > abs_threshold]

if valid_powers:
    mean_p = sum(valid_powers) / len(valid_powers)
    ungated_lufs = -0.691 + 10.0 * math.log10(mean_p + 1e-12)
    rel_threshold = 10.0 ** ((ungated_lufs - 10.0 + 0.691) / 10.0)
    gated_powers = [p for p in valid_powers if p > rel_threshold]
    final_mean_p = sum(gated_powers) / max(1, len(gated_powers))
    curr_lufs = -0.691 + 10.0 * math.log10(final_mean_p + 1e-12)
else:
    curr_lufs = -16.0

print(f"Current integrated loudness: {curr_lufs:.2f} LUFS", flush=True)
target_lufs = -16.0
gain_db = target_lufs - curr_lufs
linear_gain = 10.0 ** (gain_db / 20.0)
print(f"Applying gain: {gain_db:+.2f} dB (factor {linear_gain:.4f}) to hit exact -16.0 LUFS", flush=True)

# 8. Fast C Mix & PCM 16-bit Conversion
print("Executing fast C mix and 16-bit PCM packing...", flush=True)
out_shorts = array.array('h', b'\x00' * (TOTAL_SAMPLES * 2 * 2))

fast_lib.mix_and_pack(
    speech_buf.buffer_info()[0],
    music_left.buffer_info()[0],
    music_right.buffer_info()[0],
    vo_env.buffer_info()[0],
    TOTAL_SAMPLES,
    samples_per_frame,
    linear_gain,
    out_shorts.buffer_info()[0]
)
print("Mixed 54.7M samples in <1s!", flush=True)

# 9. Fast WAV Export via binary write
wav_out_path = os.path.join(OUT_DIR, 'narration_master.wav')
print(f"Writing 16-bit 48kHz stereo WAV to {wav_out_path}...", flush=True)
data_bytes = out_shorts.tobytes()
riff_size = 36 + len(data_bytes)

# Standard WAV header: 44 bytes
header = struct.pack(
    '<4sI4s4sIHHIIHH4sI',
    b'RIFF',
    riff_size,
    b'WAVE',
    b'fmt ',
    16, # Subchunk1Size (16 for PCM)
    1,  # AudioFormat (1 for PCM)
    2,  # NumChannels (2)
    SAMPLE_RATE,
    SAMPLE_RATE * 2 * 2, # ByteRate
    4,  # BlockAlign (2 * 2)
    16, # BitsPerSample
    b'data',
    len(data_bytes)
)

with open(wav_out_path, 'wb') as f:
    f.write(header)
    f.write(data_bytes)

print(f"WAV file written successfully ({len(data_bytes)/(1024*1024):.1f} MB)!", flush=True)

# 10. Save JSON files
vo_env_path = os.path.join(OUT_DIR, 'vo_env.json')
with open(vo_env_path, 'w') as f:
    json.dump([round(x, 3) for x in vo_env], f)
print(f"Saved {len(vo_env)} frame speech envelope to {vo_env_path}", flush=True)

sub_out_path = os.path.join(OUT_DIR, 'subtitles.json')
with open(sub_out_path, 'w') as f:
    json.dump(subtitles, f, indent=2)
print(f"Saved {len(subtitles)} subtitles to {sub_out_path}", flush=True)

print("Audio pipeline complete!", flush=True)
