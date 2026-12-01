"""Production boundary for the proven DWORD48 encoder and independent reader."""
from struct import unpack_from

from spikes.ani.decode import chunks, decode as read_frames
from spikes.ani.encode import encode as write_frames

def encode_frames(images,hotspot,steps):
    physical=len(images)
    seq=tuple(index for index,_ in steps)
    rates=tuple(rate for _,rate in steps)
    if (not 1<=physical<=60 or not 1<=len(seq)<=120 or any(type(i) is not int or not 0<=i<physical for i in seq)
        or any(type(r) is not int or r<=0 for r in rates) or sum(rates)>1800
        or len(hotspot)!=2 or any(type(p) is not int or not 0<=p<48 for p in hotspot)):
        raise ValueError("DWORD48 frame or timing limit")
    return write_frames(images,hotspot,sequence=None if seq==tuple(range(physical)) else seq,
                        rates=None if all(rate==6 for rate in rates) else rates)

def decode_playback(raw):
    if len(raw)>1024*1024:
        raise ValueError("ANI exceeds DWORD48 profile size limit")
    if len(raw)<12 or raw[:4]!=b"RIFF" or raw[8:12]!=b"ACON" or unpack_from("<I",raw,4)[0]!=len(raw)-8:
        raise ValueError("RIFF size or form mismatch")
    # Validate chunk placement in addition to the independent CUR/RIFF parser.
    seen_header=False
    header=None
    for kind,payload in chunks(raw[12:]):
        if kind==b"anih":
            seen_header=True
            header=payload
        if kind in (b"seq ",b"rate") or (kind==b"LIST" and payload[:4]==b"fram"):
            if not seen_header:
                raise ValueError("animation header must precede playback data")
        if kind in (b"INFO",b"fram"):
            raise ValueError("list type requires LIST container")
    frames,steps=read_frames(raw)
    names=("size","physical_frames","steps","width","height","bit_count","planes","default_jiffies","flags")
    result={"preview_kind":"decoded_ani","header":dict(zip(names,unpack_from("<9I",header))),
            "physical_frames":[{"index":i,"hotspot":xy} for i,(_,xy) in enumerate(frames)],
            "steps":[]}
    at=0
    for step,(i,rate) in enumerate(steps):
        result["steps"].append({"step":step,"frame":i,"jiffies":rate,"timestamp_jiffies":at,
                                "timestamp_ms":round(at*1000/60,3),"duration_ms":round(rate*1000/60,3),
                                "hotspot":frames[i][1]})
        at+=rate
    result["duration_jiffies"]=at
    return frames,steps,result

