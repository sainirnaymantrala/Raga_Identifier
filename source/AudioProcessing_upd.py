import librosa
import crepe
import numpy as np
import matplotlib.pyplot as plt

def audio_notes(start_time="", end_time="", audio_path=""):

    # --- Load audio ---
    y, sr = librosa.load(audio_path, mono=True)

    if start_time != "":
        start_sample = int(start_time * sr)
    else:
        start_sample = 0

    if end_time != "":
        end_sample = int(end_time * sr)
        y = y[start_sample:end_sample]
    else:
        y = y[start_sample:]

    # --- Predict pitch ---
    time, frequency, confidence, activation = crepe.predict(
        y, sr, step_size=10, model_capacity='medium', verbose=0
    )

    # --- Confidence filter ---
    mask = confidence > 0.8
    time = time[mask]
    frequency = frequency[mask]

    # --- Convert to raw & rounded MIDI ---
    midi_raw = librosa.hz_to_midi(frequency)
    midi_rounded = np.round(midi_raw).astype(int)

    # --- Remove short notes (slides) ---
    min_duration = 0.07  # seconds
    segments = []  # (start_time, end_time, midi_note)
    current_note = midi_rounded[0]
    seg_start = time[0]

    for i in range(1, len(midi_rounded)):
        if midi_rounded[i] != current_note:
            duration = time[i] - seg_start
            if duration >= min_duration:
                segments.append((seg_start, time[i], current_note))
            current_note = midi_rounded[i]
            seg_start = time[i]

    # Last note check
    if (time[-1] - seg_start) >= min_duration:
        segments.append((seg_start, time[-1], current_note))

    # --- Get unique pitch classes ---
    filtered_notes = [n for _, _, n in segments]
    unique_pitch_classes = sorted(
        set(librosa.midi_to_note(n, octave=False) for n in filtered_notes),
        key=lambda x: librosa.note_to_midi(x + "4")
    )
    print("Filtered pitch classes (slides removed):", unique_pitch_classes)

    # --- Build pitch-class histogram (12 bins) ---
    pitch_class_hist = np.zeros(12)
    for _, _, note in segments:
        pc = note % 12
        pitch_class_hist[pc] += 1
    if pitch_class_hist.sum() > 0:
        pitch_class_hist = pitch_class_hist / pitch_class_hist.sum()

    # --- Step 5: Krumhansl–Schmuckler key-finding ---
    major_profile = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09,
                              2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    minor_profile = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53,
                              2.54, 4.75, 3.98, 2.69, 3.34, 3.17])

    key_correlations = {}
    for i in range(12):
        # Rotate profiles
        maj_profile = np.roll(major_profile, i)
        min_profile = np.roll(minor_profile, i)

        # Correlations
        maj_corr = np.corrcoef(pitch_class_hist, maj_profile)[0, 1]
        min_corr = np.corrcoef(pitch_class_hist, min_profile)[0, 1]

        key_name_major = librosa.midi_to_note(60 + i, octave=False) + " Major"
        key_name_minor = librosa.midi_to_note(60 + i, octave=False) + " Minor"

        key_correlations[key_name_major] = maj_corr
        key_correlations[key_name_minor] = min_corr

    # Sort by correlation
    sorted_keys = dict(sorted(key_correlations.items(),
                              key=lambda item: item[1],
                              reverse=True))

    best_key = next(iter(sorted_keys))
    print("\nDetected key:", best_key)
    print("\nRanked key correlations:")
    for k, v in sorted_keys.items():
        print(f"{k}: {v:.3f}")

    # --- Plot raw vs rounded + sustained segments ---
    plt.figure(figsize=(12, 6))

    # Raw and rounded
    plt.plot(time, midi_raw, '.', alpha=0.3, label="Raw MIDI", color='gray')
    plt.plot(time, midi_rounded, '.', alpha=0.5, label="Rounded MIDI", color='orange')

    # Sustained notes (green segments)
    for start, end, note in segments:
        plt.hlines(note, start, end, color='green', linewidth=2, alpha=0.8)

    # Y-axis as note names
    yticks = range(int(min(midi_rounded)) - 1, int(max(midi_rounded)) + 2)
    plt.yticks(yticks, [librosa.midi_to_note(m, octave=True) for m in yticks])

    plt.xlabel("Time (s)")
    plt.ylabel("MIDI Note")
    plt.title("Pitch Detection: Raw vs Rounded (Sustained Notes Only)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.show()

    return unique_pitch_classes, sorted_keys
