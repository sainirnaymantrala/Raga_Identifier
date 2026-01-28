import librosa, librosa.display
import matplotlib.pyplot as plt
import numpy as np

# Load file
song = r"Audio_Samples\ARABHI G.wav"
audio, sr = librosa.load(song)
audio_harm, audio_perc = librosa.effects.hpss(audio)

ad = audio  # signal we will analyze

# Constant-Q transform
C = np.abs(librosa.cqt(ad, sr=sr))
chroma = librosa.feature.chroma_cqt(C=C, sr=sr)
chromaBASE = chroma.copy()

# Onset detection
onset_frames = librosa.onset.onset_detect(y=ad, sr=sr)
onset_frames = np.concatenate([[0], onset_frames, [chroma.shape[1]]])
onset_times = librosa.frames_to_time(onset_frames, sr=sr)

# Plot waveform
plt.subplot(3, 1, 1)
librosa.display.waveshow(y=ad, sr=sr, axis='s')
plt.vlines(x=onset_times, ymin=min(ad), ymax=max(ad), colors="r")

# Plot original chroma
plt.subplot(3, 1, 2)
librosa.display.specshow(chromaBASE, x_axis="time", y_axis="chroma")
plt.colorbar()

# Simplify chroma: keep only the strongest note in each onset segment
for x in range(len(onset_frames) - 1):
    onsetFrame = onset_frames[x]
    frame = chroma[:, onsetFrame].flatten()
    strong = np.argmax(frame)  # strongest chroma bin
    chroma[:, onsetFrame:onset_frames[x+1]] = 0
    chroma[strong, onsetFrame:onset_frames[x+1]] = 1

# Which notes appear at all?
notes = []
for x in range(0, len(chroma)):
    prescense = np.where(chroma[x] == 1.0)
    notes.append(len(prescense[0]))
print("Notes detected:", notes)

# Plot reduced chroma
plt.subplot(3, 1, 3)
librosa.display.specshow(chroma, x_axis="time", y_axis="chroma")
plt.vlines(onset_times, ymin=0, ymax=12, colors="r")
plt.colorbar()

plt.tight_layout()
plt.show()
