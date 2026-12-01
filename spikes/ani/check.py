"""Generate fixture bytes and verify expected playback and pixels."""
from pathlib import Path
from tempfile import TemporaryDirectory
from struct import unpack_from
from PIL import Image
from encode import encode
from decode import decode

OUTPUT = Path(__file__).resolve().parents[1] / "out"

def main():
    frames = []
    for index in range(12):
        frame = Image.new("RGBA", (48, 48))
        for x, y, color in [(1, 1, (255, 0, 0, 255)), (46, 1, (0, 255, 0, 192)),
                            (1, 46, (0, 0, 255, 64)), (46, 46, (255, 200, 0, 255)),
                            (15 + index, 23, (index + 50, 90, 128, 255))]:
            frame.putpixel((x, y), color)
        frames.append(frame)
    for name, sequence, rates in [
        ("fixture-default", None, None),
        ("fixture-sequenced", (2, 0, 2, 1), (3, 6, 9, 12)),
    ]:
        physical = frames if sequence is None else frames[:3]
        raw = encode(physical, (11, 19), sequence, rates)
        decoded, steps = decode(raw)
        expected = tuple(zip(sequence, rates)) if sequence else tuple((i, 6) for i in range(12))
        assert steps == expected
        assert len(decoded) == len(physical)
        for (image, hotspot), expected_image in zip(decoded, physical, strict=True):
            assert hotspot == (11, 19) and image.tobytes() == expected_image.tobytes()
        start = raw.index(b"icon") + 8
        assert unpack_from("<II", raw, start + 14) == (9640, 22)
        assert unpack_from("<I", raw, start + 42)[0] == 9600
        assert raw[start + 62:start + 62 + 192] == bytes(192)
        assert raw[start + 9278:start + 9286] == b"\xff" * 6 + bytes(2)
        assert b"INAM\x07\x00\x00\x00Spike\x00\x00\x00" in raw
        mask_byte = start + 9278
        for invalid in (raw[:-1], raw[:mask_byte] + bytes(1) + raw[mask_byte+1:]):
            try:
                decode(invalid)
            except ValueError:
                pass
            else:
                raise AssertionError("bad fixture accepted")
        (OUTPUT / f"{name}.ani").write_bytes(raw)
        decoded[steps[0][0]][0].save(OUTPUT / f"{name}-preview.png")
        print(f"{name}: {len(raw)} bytes; {len(decoded)} physical frames; {steps}")
    print("Internal fixture checks passed")

if __name__ == "__main__":
    main()
