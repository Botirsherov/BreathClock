# Day 06: BreathClock (Threshold Edition) 🫁

A real-time Digital Signal Processing (DSP) application that captures microphone input, calculates the root-mean-square (RMS) volume envelope, and tracks human breathing by detecting when the wave crosses a specific amplitude threshold.

This project was specifically tuned to handle strict Windows Realtek audio drivers by utilizing 32-bit floating-point audio streams.

## 🚀 How it Works
1. **Audio Capture**: PyAudio streams raw 32-bit float audio chunks at 44.1kHz.
2. **RMS Calculation**: We calculate the Root Mean Square of the chunk to find its actual physical power/volume.
3. **Butterworth Low-Pass Filter**: Breathing is a very low-frequency event. We use a $0.33\text{ Hz}$ cutoff to remove all high-frequency noise (like typing or fans).
4. **State-Machine Threshold**: A breath is registered the exact moment the wave crosses above the red dashed line (`BREATH_THRESHOLD`).
5. **BPM Calculation**: The app calculates a rolling average of your Breaths-Per-Minute strictly using the timestamps of threshold-crossing events.

## 🛠️ Installation & Setup

### Prerequisites
Ensure you have the system audio libraries installed before grabbing Python packages.

* **macOS**: `brew install portaudio`
* **Linux**: `sudo apt-get install portaudio19-dev`

### Python Packages
Activate your virtual environment and run:
```bash
pip install -r requirements.txt