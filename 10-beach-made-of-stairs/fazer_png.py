"""Write a Landscape height array as an RGBA8 PNG (R = hi byte, G = lo byte, B = 0, A = 255) + the matching _u16.bin.
    python fazer_png.py <src_name> <dst_name>      copy data/<src>_u16.bin to data/<dst>.png (no-op test)
Used as a library by corrigir_costa.py (escreve(u16, name))."""
import os
import struct
import sys
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
N = 505


def escreve(u16: np.ndarray, name: str) -> None:
    u16 = np.ascontiguousarray(u16.astype(np.uint16).reshape(N, N))
    rgba = np.zeros((N, N, 4), np.uint8)
    rgba[..., 0] = u16 >> 8
    rgba[..., 1] = u16 & 0xFF
    rgba[..., 3] = 255
    raw = b"".join(b"\x00" + rgba[y].tobytes() for y in range(N))

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", N, N, 8, 6, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    open(os.path.join(ROOT, "data", f"{name}.png"), "wb").write(png)
    u16.tofile(os.path.join(ROOT, "data", f"{name}_u16.bin"))


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    u = np.fromfile(os.path.join(ROOT, "data", f"{src}_u16.bin"), np.uint16)
    escreve(u, dst)
    print("wrote", dst, ".png and _u16.bin from", src)
