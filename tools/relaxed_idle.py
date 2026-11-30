"""Add eight degrees of resting elbow flexion to the giant's authored idle loop."""
import json
import math
import struct


def write_relaxed_idle(source, destination):
    data = bytearray(source.read_bytes())
    json_size = struct.unpack_from("<I", data, 12)[0]
    model = json.loads(data[20:20 + json_size])
    binary_offset = 28 + json_size
    idle = next(clip for clip in model["animations"] if clip["name"] == "idle")
    forearms = {"lowerarm_l", "lowerarm_r"}
    updated = set()
    sin_half = math.sin(math.radians(8) / 2)
    cos_half = math.cos(math.radians(8) / 2)
    for channel in idle["channels"]:
        target = channel["target"]
        bone = model["nodes"][target["node"]]["name"]
        if bone not in forearms or target["path"] != "rotation":
            continue
        sampler = idle["samplers"][channel["sampler"]]
        index = sampler["output"]
        accessor = model["accessors"][index]
        view = model["bufferViews"][accessor["bufferView"]]
        # These two tracks own their buffers in the pinned Giantborn clip library.
        assert sum(s["output"] == index for a in model["animations"] for s in a["samplers"]) == 1
        assert sum(a.get("bufferView") == accessor["bufferView"] for a in model["accessors"]) == 1
        assert accessor["componentType"] == 5126 and accessor["type"] == "VEC4"
        assert sampler.get("interpolation", "LINEAR") == "LINEAR"
        start = binary_offset + view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        for frame in range(accessor["count"]):
            offset = start + frame * view.get("byteStride", 16)
            x, y, z, w = struct.unpack_from("<4f", data, offset)
            # Compose each source key with a rotation about the local elbow hinge.
            struct.pack_into("<4f", data, offset, x*cos_half + w*sin_half,
                             y*cos_half + z*sin_half, z*cos_half - y*sin_half,
                             w*cos_half - x*sin_half)
        updated.add(bone)
    assert updated == forearms
    destination.write_bytes(data)
