import numpy as np

MAX_FRAMES = 100
FEATURE_DIM = 75


def preprocess_sequence(skeleton):
    seq = np.zeros((MAX_FRAMES, FEATURE_DIM))

    length = min(len(skeleton), MAX_FRAMES)
    seq[:length, :] = skeleton[:length]

    # normalize (hip)
    for t in range(MAX_FRAMES):
        hip = seq[t, 0:3]
        seq[t] -= np.tile(hip, 25)

    # velocity
    velocity = np.zeros_like(seq)
    velocity[1:] = seq[1:] - seq[:-1]

    # concat → (100,150)
    features = np.concatenate([seq, velocity], axis=1)

    return features