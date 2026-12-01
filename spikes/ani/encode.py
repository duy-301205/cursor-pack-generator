"""48-pixel spike writer. A CUR payload exists only inside ANI."""
from struct import pack

SIZE = 48

def chunk(tag, payload):
    return tag + pack("<I", len(payload)) + payload + bytes(len(payload) % 2)

def frame_payload(image, hotspot):
    if image.mode != "RGBA" or image.size != (SIZE, SIZE):
        raise ValueError("expected 48x48 RGBA")
    if any(not 0 <= p < SIZE for p in hotspot):
        raise ValueError("hotspot outside frame")
    source = image.tobytes()
    xor = bytearray()
    mask = bytearray()
    for row in reversed(range(SIZE)):
        bits = bytearray(8)
        for column in range(SIZE):
            index = (row * SIZE + column) * 4
            r, g, b, a = source[index:index + 4]
            xor.extend((b, g, r, a) if a else (0, 0, 0, 0))
            if not a:
                bits[column // 8] |= 128 >> (column % 8)
        mask.extend(bits)
    bitmap = pack("<IiiHHIIiiII", 40, SIZE, SIZE * 2, 1, 32, 0,
                  len(xor) + len(mask), 0, 0, 0, 0) + xor + mask
    return pack("<HHHBBBBHHII", 0, 2, 1, SIZE, SIZE, 0, 0,
                *hotspot, len(bitmap), 22) + bitmap

def encode(frames, hotspot, sequence=None, rates=None):
    steps = len(frames) if sequence is None else len(sequence)
    data = chunk(b"anih", pack("<9I", 36, len(frames), steps, 0, 0, 0, 0,
                               6, 1 if sequence is None else 3))
    if sequence is not None:
        data += chunk(b"seq ", pack(f"<{steps}I", *sequence))
    if rates is not None:
        data += chunk(b"rate", pack(f"<{steps}I", *rates))
    data += chunk(b"LIST", b"INFO" + chunk(b"INAM", b"Spike\x00\x00"))
    data += chunk(b"LIST", b"fram" + b"".join(
        chunk(b"icon", frame_payload(frame, hotspot)) for frame in frames))
    return chunk(b"RIFF", b"ACON" + data)
