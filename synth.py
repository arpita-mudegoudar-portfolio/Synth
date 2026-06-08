import numpy as np
import sounddevice as sd
import mido
import threading

SAMPLE_RATE = 44100
AMPLITUDE = 0.708

ATTACK_TIME = 0.010
RELEASE_TIME = 0.010

current_freq = 440.0
phase = 0.0

playing = False
envelope = 0.0
state = "off"

lock = threading.Lock()


def midi_to_freq(note):
    return 440.0 * (2 ** ((note - 69) / 12))


def audio_callback(outdata, frames, time, status):
    global phase
    global envelope
    global state

    buffer = np.zeros(frames, dtype=np.float32)

    with lock:
        freq = current_freq
        active = playing

    for i in range(frames):

        if state == "attack":
            envelope += 1.0 / (ATTACK_TIME * SAMPLE_RATE)
            if envelope >= 1.0:
                envelope = 1.0
                state = "on"

        elif state == "release":
            envelope -= 1.0 / (RELEASE_TIME * SAMPLE_RATE)
            if envelope <= 0.0:
                envelope = 0.0
                state = "off"

        if active or envelope > 0:

            sample = (2.0 * phase - 1.0)

            buffer[i] = sample * envelope * AMPLITUDE

            phase += freq / SAMPLE_RATE

            if phase >= 1.0:
                phase -= 1.0

    outdata[:, 0] = buffer


def midi_listener():
    global current_freq
    global playing
    global state

    ports = mido.get_input_names()

    print("\nAvailable MIDI input devices:\n")

    for p in ports:
        print(p)

    print("\nOpening SynthPort 1...\n")

    with mido.open_input("SynthPort 1") as port:

        for msg in port:

            if msg.type == "note_on" and msg.velocity > 0:

                with lock:
                    current_freq = midi_to_freq(msg.note)
                    playing = True
                    state = "attack"

                print("NOTE ON:", msg.note)

            elif msg.type == "note_off" or (
                msg.type == "note_on"
                and msg.velocity == 0
            ):

                with lock:
                    playing = False
                    state = "release"

                print("NOTE OFF:", msg.note)


thread = threading.Thread(
    target=midi_listener,
    daemon=True
)

thread.start()

with sd.OutputStream(
    channels=1,
    callback=audio_callback,
    samplerate=SAMPLE_RATE,
    blocksize=256,
):

    print("--------------------------------")
    print("Simple MIDI Synth Running")
    print("Press keys in VMPK")
    print("Ctrl+C to quit")
    print("--------------------------------")

    input()