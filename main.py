import collections
import sys
import time
import matplotlib.animation as animation
import matplotlib.pyplot as plt
import numpy as np
import pyaudio
from scipy import signal

# --- Configuration ---
CHUNK = 1024
RATE = 44100
CHANNELS = 1
FORMAT = pyaudio.paFloat32
WINDOW_SEC = 10

MAX_CHUNKS = int(RATE / CHUNK * WINDOW_SEC)

# --- Threshold Settings ---
BREATH_THRESHOLD = 0.002

# DSP Filter Settings
effective_rate = RATE / CHUNK
nyquist = effective_rate / 2
normalized_cutoff = min(0.33 / nyquist, 0.95)
B, A = signal.butter(2, normalized_cutoff, btype="low")

# Data stores
envelope_data = collections.deque([0.0] * MAX_CHUNKS, maxlen=MAX_CHUNKS)
breath_times = []
bpm_display = [0.0]
filter_state = np.zeros(max(len(A), len(B)) - 1)

# State machine flags
is_above_threshold = False
total_breaths = [0]

try:
    pa = pyaudio.PyAudio()
    device_index = None
    for i in range(pa.get_device_count()):
        info = pa.get_device_info_by_index(i)
        if info["maxInputChannels"] > 0:
            device_index = i
            print(f"[INFO] Using mic: {info['name']}")
            break

    if device_index is None:
        print("ERROR: No microphone found.")
        sys.exit(1)

    stream = pa.open(
        format=FORMAT,
        channels=CHANNELS,
        rate=RATE,
        input=True,
        input_device_index=device_index,
        frames_per_buffer=CHUNK,
    )
    print("Mic stream opened successfully.")
except Exception as e:
    print(f"ERROR opening microphone: {e}")
    sys.exit(1)


fig, ax = plt.subplots(figsize=(10, 5))
(line,) = ax.plot([], [], lw=2, color="cyan", label="Breath Envelope")

threshold_line = ax.axhline(
    y=BREATH_THRESHOLD,
    color="#ef5350",
    linestyle="--",
    linewidth=1.5,
    label="Threshold",
)

ax.set_xlim(0, WINDOW_SEC)
ax.set_ylim(0, 0.01)
ax.set_title("BreathClock - Live Waveform & BPM", fontsize=14)
ax.set_xlabel("Time (Seconds)")
ax.set_ylabel("Amplitude")
ax.legend(loc="upper right")
ax.grid(True, linestyle="--", alpha=0.5)

bpm_text = ax.text(
    0.05,
    0.9,
    "",
    transform=ax.transAxes,
    fontsize=14,
    fontweight="bold",
    color="white",
    bbox=dict(facecolor="black", alpha=0.7),
)

count_text = ax.text(
    0.05,
    0.8,
    "",
    transform=ax.transAxes,
    fontsize=12,
    color="#cccccc",
    bbox=dict(facecolor="black", alpha=0.7),
)


def process_audio():
    global filter_state, is_above_threshold
    while stream.get_read_available() >= CHUNK:
        try:
            raw_data = stream.read(CHUNK, exception_on_overflow=False)
            samples = np.frombuffer(raw_data, dtype=np.float32)

            rms = np.sqrt(np.mean(samples**2))
            filtered, filter_state = signal.lfilter(B, A, [rms], zi=filter_state)
            envelope_val = abs(filtered[0])

            envelope_data.append(envelope_val)

            if envelope_val > BREATH_THRESHOLD and not is_above_threshold:
                is_above_threshold = True
                breath_times.append(time.time())
                total_breaths[0] += 1
            elif envelope_val < BREATH_THRESHOLD * 0.8:
                is_above_threshold = False

        except IOError:
            pass

    now = time.time()
    while breath_times and (now - breath_times[0] > 30):
        breath_times.pop(0)

    if len(breath_times) >= 2:
        intervals = np.diff(breath_times)
        if len(intervals) > 0:
            avg_interval = np.mean(intervals)
            bpm = 60.0 / avg_interval
            bpm_display[0] = 0.7 * bpm_display[0] + 0.3 * bpm
            return

    bpm_display[0] = 0.0


def update(frame):
    process_audio()

    if len(envelope_data) > 0:
        env_array = np.array(envelope_data)
        x_axis = np.linspace(0, WINDOW_SEC, len(env_array))
        line.set_data(x_axis, env_array)

        max_val = max(env_array) if any(env_array) else 0.005
        ax.set_ylim(0, max(max_val * 1.5, BREATH_THRESHOLD * 2))

    if bpm_display[0] > 0:
        bpm_text.set_text(f"BPM: {bpm_display[0]:.1f}")
    else:
        bpm_text.set_text("BPM: ---")

    count_text.set_text(f"Total Breaths: {total_breaths[0]}")

    return line, bpm_text, count_text


ani = animation.FuncAnimation(
    fig, update, interval=50, blit=True, cache_frame_data=False
)
plt.style.use("dark_background")

try:
    print("[INFO] Starting BreathClock... Close the window to exit.")
    plt.show()
except KeyboardInterrupt:
    print("\n[INFO] Stopped by user.")
finally:
    print("[INFO] Cleaning up audio streams...")
    stream.stop_stream()
    stream.close()
    pa.terminate()
    print("[INFO] Done!")