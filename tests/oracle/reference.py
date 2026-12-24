import json
import math
import os
import struct
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
from random import Random

REPOSITORY = Path(__file__).resolve().parents[2]
GROOVE = os.environ.get("GROOVE", str(REPOSITORY / "build" / "groove"))
RATE = 44100
TOTAL = 9137


def call(*args):
    done = subprocess.run([str(a) for a in args], capture_output=True)
    assert done.returncode == 0, (args, done.returncode, done.stderr.decode()[-600:])
    return done.stdout


def groove(*args, code=0):
    done = subprocess.run([GROOVE, *map(str, args)], capture_output=True)
    assert done.returncode == code, (args, done.returncode, done.stderr.decode()[-600:])
    if code == 2:
        assert done.stderr.startswith(b"groove: "), done.stderr
    return done.stdout


def query(*args):
    return json.loads(groove(*args, "--json"))


def raw_pcm(path):
    return call("flac", "-dsc", "--force-raw-format", "--endian=little", "--sign=signed", path)


def ffmpeg_pcm(path, form):
    return call("ffmpeg", "-v", "error", "-i", path, "-f", form, "-")


def write_wave(path, samples, channels=2, bits=16, rate=RATE):
    with wave.open(str(path), "wb") as stream:
        stream.setnchannels(channels)
        stream.setsampwidth(bits // 8)
        stream.setframerate(rate)
        stream.writeframes(bytes(b ^ 128 for b in samples) if bits == 8 else bytes(samples))
    return path


def noise(channels, bits, total, kind):
    rng = Random(50137)
    result = bytearray()
    top = (1 << (bits - 1)) - 1
    for i in range(total):
        shared = rng.randrange(-top - 1, top + 1)
        for channel in range(channels):
            value = rng.randrange(-top - 1, top + 1)
            if kind == "silence":
                value = 0
            elif kind == "ramp":
                value = ((i * 13 + channel) & 127) - 64
            elif kind == "correlated":
                value = (shared >> 1) + channel
            elif kind == "wasted":
                value &= ~15
            elif i == 0:
                value = -top - 1 if channel == 0 else top
            result.extend(value.to_bytes(bits // 8, "little", signed=True))
    return bytes(result)


def metadata(path):
    raw = Path(path).read_bytes()
    assert raw[:4] == b"fLaC"
    at, blocks, last = 4, [], False
    while not last:
        last, kind, size = raw[at] >= 128, raw[at] & 127, int.from_bytes(raw[at + 1:at + 4], "big")
        blocks.append((kind, raw[at + 4:at + 4 + size]))
        at += 4 + size
    return blocks, raw[at:]


def assemble(blocks, audio):
    result = bytearray(b"fLaC")
    for i, (kind, body) in enumerate(blocks):
        result += bytes([kind | (128 if i + 1 == len(blocks) else 0)]) + len(body).to_bytes(3, "big") + body
    return bytes(result + audio)


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="groove-")
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        self.pcm = bytearray()
        for i in range(TOTAL):
            t = i / RATE
            left = round(27000 * math.sin(math.tau * 440 * t) * (1 - i / TOTAL))
            right = left // 2 + round(8250 * math.sin(math.tau * 880 * t))
            self.pcm.extend(struct.pack("<hh", left, right))
        self.pcm = bytes(self.pcm)
        self.wav = write_wave(self.work / "glass.wav", self.pcm)
        self.flac = self.work / "glass.flac"
        call("flac", "-sf", "-8", "-b", "1024", "-S", "0", "-S", "7100", "-T", "ARTIST=Río", "-T", "ARTIST=Glass", "-o", self.flac, self.wav)

    def assertDecodes(self, path, samples, bits=16):
        call("flac", "-ts", path)
        self.assertEqual(raw_pcm(path), samples)
        self.assertEqual(ffmpeg_pcm(path, "s8" if bits == 8 else f"s{bits}le"), samples)

    def assertClose(self, got, wanted, tolerance):
        self.assertLessEqual(abs(got - wanted), tolerance, (got, wanted))

    def damaged(self, source, name, frames):
        rows = query("frames", source)
        data = bytearray(Path(source).read_bytes())
        for i in frames:
            data[rows[i]["at"] + rows[i]["size"] - 1] ^= 16
        (self.work / name).write_bytes(data)
        return self.work / name
