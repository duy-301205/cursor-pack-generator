"""Independent reader for the generated 48x48 DWORD profile."""
from struct import unpack_from
from PIL import Image

def require(condition, detail):
    if not condition:
        raise ValueError(detail)

def chunks(data):
    offset = 0
    while offset < len(data):
        require(offset + 8 <= len(data), "chunk header")
        tag, size = unpack_from("<4sI", data, offset)
        start = offset + 8
        end = start + size
        offset = end + size % 2
        require(offset <= len(data), "chunk payload or pad")
        require(not size % 2 or data[end] == 0, "nonzero pad")
        yield tag, data[start:end]

def read_frame(raw):
    require(len(raw) == 9662, "CUR size")
    directory = unpack_from("<HHHBBBBHHII", raw)
    require(directory[:7] == (0, 2, 1, 48, 48, 0, 0), "CUR directory")
    x, y, count, offset = directory[7:]
    require(x < 48 and y < 48 and count == 9640 and offset == 22, "CUR entry")
    require(unpack_from("<IiiHHII", raw, offset) ==
            (40, 48, 96, 1, 32, 0, 9600), "DIB header")
    pixel = raw[62:9278]
    mask = raw[9278:]
    rows = []
    for row in range(47, -1, -1):
        row_bytes = pixel[row * 192:(row + 1) * 192]
        packed_mask = int.from_bytes(mask[row * 8:(row + 1) * 8], "big")
        expected = sum((1 << (63 - x)) for x in range(48)
                       if row_bytes[4 * x + 3] == 0)
        require(packed_mask == expected, "AND mask")
        rows.append(row_bytes)
    return Image.frombytes("RGBA", (48, 48), b"".join(rows), "raw", "BGRA"), (x, y)

def decode(raw):
    require(len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"ACON"
            and unpack_from("<I", raw, 4)[0] == len(raw) - 8, "RIFF size or form")
    records = {}
    for tag, data in chunks(raw[12:]):
        if tag == b"LIST":
            tag, data = data[:4], data[4:]
        require(tag in (b"anih", b"fram", b"INFO", b"seq ", b"rate")
                and tag not in records, "unexpected chunk")
        records[tag] = data
    require(len(records.get(b"anih", b"")) == 36 and b"fram" in records, "animation header")
    size, count, steps, width, height, depth, planes, delay, flags = unpack_from(
        "<9I", records[b"anih"])
    require(size == 36 and 1 <= count <= 60 and 1 <= steps <= 120
            and (width, height, depth, planes) == (0, 0, 0, 0)
            and flags in (1, 3), "animation fields")
    frames = []
    for tag, data in chunks(records[b"fram"]):
        require(tag == b"icon" and len(frames) < count, "frame chunk")
        frames.append(read_frame(data))
    require(len(frames) == count and len({xy for _, xy in frames}) == 1, "frame geometry")
    def table(tag):
        payload = records.get(tag, b"")
        require(len(payload) == steps * 4, "table length")
        return unpack_from(f"<{steps}I", payload)
    if flags == 3:
        sequence = table(b"seq ")
    else:
        require(steps == count and b"seq " not in records, "implicit sequence")
        sequence = tuple(range(count))
    rates = table(b"rate") if b"rate" in records else (delay,) * steps
    require(all(i < count for i in sequence) and all(rates) and sum(rates) <= 1800,
            "playback steps")
    if b"INFO" in records:
        tuple(chunks(records[b"INFO"]))
    return frames, tuple(zip(sequence, rates, strict=True))
