import librosa
import crepe
import numpy as np
import matplotlib.pyplot as plt
from collections import Counter

# Load audio
audio_path = r"Audio_Samples\ARABHI G.wav"
y, sr = librosa.load(audio_path, mono=True)

# Predict pitch
time, frequency, confidence, activation = crepe.predict(
    y, sr, step_size=10, model_capacity='medium', verbose=0
)

# Step 1: Filter by confidence
mask = confidence > 0.8
time = time[mask]
frequency = frequency[mask]

# Step 2: Convert to MIDI
midi_raw = librosa.hz_to_midi(frequency)
midi_rounded = np.round(midi_raw).astype(int)

# Step 3: Collapse consecutive duplicates (removes slide "flicker" frames)
collapsed_notes = []
collapsed_times = []
prev_note = None
for t, note in zip(time, midi_rounded):
    if note != prev_note:
        collapsed_notes.append(note)
        collapsed_times.append(t)
        prev_note = note

# Step 4: Count note occurrences (fast notes still count)
note_names = [librosa.midi_to_note(n, octave=False) for n in collapsed_notes]
note_counts = Counter(note_names)

# Step 5: Print
print("Unique pitch classes:", sorted(note_counts.keys(), key=lambda x: librosa.note_to_midi(x + "4")))
print("Note occurrence counts:")
for note, count in note_counts.items():
    print(f"{note}: {count}")

# Step 6: Plot
plt.figure(figsize=(12, 6))
plt.plot(time, midi_raw, '.', alpha=0.3, label="Raw MIDI", color='gray')
plt.plot(time, midi_rounded, '.', alpha=0.5, label="Rounded MIDI", color='orange')
plt.scatter(collapsed_times, collapsed_notes, color='green', label="Counted Notes", zorder=3)

# Y-axis as note names
yticks = range(int(min(midi_rounded)) - 1, int(max(midi_rounded)) + 2)
plt.yticks(yticks, [librosa.midi_to_note(m, octave=True) for m in yticks])

plt.xlabel("Time (s)")
plt.ylabel("MIDI Note")
plt.title("Pitch Detection: Raw vs Rounded (Counted Notes)")
plt.legend()
plt.grid(True, alpha=0.3)
plt.show()
