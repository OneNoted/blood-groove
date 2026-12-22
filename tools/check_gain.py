import json
import math
import struct
import wave

from check_encode import reference_pcm
from check_loudness import close, levels
from check_metadata import fresh, parts
from verify import call, groove, query


def signal():
    pcm = bytearray()
    for i in range(9600):
        volume = min(1.0, i/200, (9599-i)/200)
        a = round(28000*volume)*(1 if i%4 < 2 else -1)
        b = round(7000*volume*math.cos(2*math.pi*i*340/16000))
        pcm.extend(struct.pack("<hh", a, b))
    wav = fresh("between.wav")
    with wave.open(str(wav), "wb") as stream:
        stream.setparams((2, 2, 16000, 9600, "NONE", ""))
        stream.writeframes(pcm)
    return wav, pcm


def check_filter(samples, report, start):
    taps = [14,-239,-155,-68,90,240,271,122,-161,-424,-477,-218,
            272,730,832,390,-487,-1364,-1641,-838,1125,3810,6388,7964]
    taps += taps[::-1]
    result = [0]*(4*len(samples)+44)
    for i, sample in enumerate(samples):
        for j, coefficient in enumerate(taps):
            result[4*i+j] += coefficient*sample
    magnitudes = list(map(abs, result))
    peak = max(magnitudes)
    close(report["interpolated_db"], 20*math.log10(peak/(8192*32768)), 1e-8)
    assert report["at_eighth"] == start*8+2*magnitudes.index(peak)-47
    assert report["above"] == sum(x > 8192*32768 for x in magnitudes)


def rounded_samples(raw, multiplier):
    out = bytearray()
    for value, in struct.iter_unpack("<h", raw):
        v = math.floor(abs(value)*multiplier+0.5)
        out.extend(struct.pack("<h", v if value > 0 else -v))
    return out


def verify():
    wav, pcm = signal()
    start, stop = 305, 8155
    readings = json.loads(groove("headroom", wav, "--range", str(start), str(stop), "--ceiling", "0", "--json"))
    assert readings["planes"][0]["sample_db"] < 0 and readings["planes"][0]["interpolated_db"] > 1
    for channel in (0,1):
        values = [pair[channel] for pair in struct.iter_unpack("<hh", pcm)]
        check_filter(values[start:stop], readings["planes"][channel], start)
    flac = fresh("between.flac")
    call("flac", "-sf", "-b", "576", "-o", flac, wav)
    cover = fresh("between.png")
    call("ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=16x16", "-frames:v", "1", "-threads", "1", cover)
    cue = fresh("between.cue")
    cue.write_text("TRACK 01 AUDIO\nINDEX 01 0\nTRACK 02 AUDIO\nINDEX 01 6101\n")
    call("metaflac", "--set-tag=REPLAYGAIN_TRACK_GAIN=5 dB", "--set-tag=TITLE=Spacing",
         f"--import-cuesheet-from={cue}", f"--import-picture-from={cover}", flac)
    for name, target, limited in [("soft", "-18", False), ("hot", "-1", True)]:
        path = fresh(f"between-{name}.flac")
        args = ["--target", target, "--ceiling", "-2", "--json"]
        preview = json.loads(groove("normalize-plan", flac, *args))
        assert not path.exists()
        report = json.loads(groove("normalize", flac, path, *args))
        assert report["limited"] == limited and report["multiplier"] == preview["multiplier"]
        reference_pcm(path, 16, rounded_samples(pcm, report["multiplier"]))
        assert [x for x in parts(flac)[0] if x[0] in [5,6]] == [x for x in parts(path)[0] if x[0] in [5,6]]
        assert b"REPLAYGAIN" not in groove("tags", path)
        assert call("metaflac", "--show-tag=title", path) == b"TITLE=Spacing\n"
        assert query("verify", path)["cue_tracks"] == 2
        assert query("headroom", path)["max_gain_db"] >= 1.0
        actual = report["after"]["levels"]["integrated"]["lufs"]
        close(actual, levels(path)[-1]["I"], 0.06)
        if not limited:
            close(actual, -18.0, 0.005)
        else:
            assert actual < float(target)
            assert 0.0 <= report["after"]["peaks"]["max_gain_db"] < 0.01
        groove("normalize", flac, path, *args, reject=True)
    print("verified exact FIR positions, two gain paths, FFmpeg loudness, native PCM, cues and artwork")


if __name__ == "__main__":
    verify()
