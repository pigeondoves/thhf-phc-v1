#!/usr/bin/env python3
import os
import json
import struct
import hashlib

MAGIC = b"THHF_ORG_V1\x00"
ALIGN = 64

SECTIONS = [
    ("poincare_bin", "poincare_16d.bin"),
    ("poincare_meta", "poincare_16d_meta.json"),
    ("phb_distillate", "organism_v1.phb"),
    ("vocab_152k", "vocab_152k.json"),
    ("cnb_connectome", "organism_v2.cnb"),
    ("cnb_meta", "cnb_nodes_meta.json"),
    ("tcb_tropical", "organism_v3.tcb"),
    ("tcb_meta", "tcb_meta.json"),
    ("qi_params", "qi_ph_params.npz"),
    ("zma_physics", "zma_layer_physics.json"),
    ("suwen_canon", "suwen_canon_index.json"),
    ("thhf_config", "thhf_config.json"),
]

class OrganismContainer:
    """Zero-copy mmap/offset reader for unified weights/thhf_organism.bin."""
    def __init__(self, bin_path: str):
        self.bin_path = bin_path
        self.toc = {}
        with open(bin_path, "rb") as f:
            magic = f.read(12)
            assert magic == MAGIC, f"Invalid container magic: {magic}"
            (count,) = struct.unpack("<I", f.read(4))
            for _ in range(count):
                raw_name, offset, size, sha_hex = struct.unpack("<16sQQ64s", f.read(96))
                name = raw_name.split(b"\x00", 1)[0].decode("ascii")
                self.toc[name] = (offset, size, sha_hex.decode("ascii"))

    def read_bytes(self, section: str) -> bytes:
        offset, size, _ = self.toc[section]
        with open(self.bin_path, "rb") as f:
            f.seek(offset)
            return f.read(size)

    def read_json(self, section: str):
        return json.loads(self.read_bytes(section).decode("utf-8"))

def pack_weights(weights_dir: str, out_name: str = "thhf_organism.bin") -> str:
    payloads = []
    for sec_name, fname in SECTIONS:
        fp = os.path.join(weights_dir, fname)
        if os.path.exists(fp):
            data = open(fp, "rb").read()
            sha = hashlib.sha256(data).hexdigest().encode("ascii")
            payloads.append((sec_name.encode("ascii"), data, sha))

    header_size = 16 + len(payloads) * 96
    cur_offset = (header_size + ALIGN - 1) // ALIGN * ALIGN

    toc_bytes = bytearray()
    body_chunks = [b"\x00" * (cur_offset - header_size)]

    for name_b, data, sha in payloads:
        size = len(data)
        toc_bytes += struct.pack("<16sQQ64s", name_b, cur_offset, size, sha)
        pad = (ALIGN - (size % ALIGN)) % ALIGN
        body_chunks.append(data + b"\x00" * pad)
        cur_offset += size + pad

    out_path = os.path.join(weights_dir, out_name)
    with open(out_path, "wb") as out:
        out.write(MAGIC)
        out.write(struct.pack("<I", len(payloads)))
        out.write(toc_bytes)
        for chunk in body_chunks:
            out.write(chunk)

    return out_path

if __name__ == "__main__":
    w_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../weights"))
    out_p = pack_weights(w_dir)
    reader = OrganismContainer(out_p)
    # Verify SHA-256 of every packed section
    for sec, (off, sz, sha) in reader.toc.items():
        actual_sha = hashlib.sha256(reader.read_bytes(sec)).hexdigest()
        assert actual_sha == sha, f"Checksum mismatch in {sec}"
        print(f"  [OK] {sec:<16} | offset={off:<8} | size={sz:<8} B | sha256={sha[:12]}...")
    print(f"\n[PACKED] {out_p} ({os.path.getsize(out_p) / (1024*1024):.2f} MB) | Old files preserved.")

import os
try:
    from .pack_organism import OrganismContainer, SECTIONS
except ImportError:
    from pack_organism import OrganismContainer, SECTIONS

def ensure_container_ready(weights_dir: str) -> str:
    bin_p = os.path.join(weights_dir, "thhf_organism.bin")
    if not os.path.exists(bin_p):
        return weights_dir
    import tempfile
    cache_dir = os.path.join(tempfile.gettempdir(), "thhf_org_cache")
    os.makedirs(cache_dir, exist_ok=True)
    reader = OrganismContainer(bin_p)
    for sec_name, fname in SECTIONS:
        target = os.path.join(cache_dir, fname)
        if not os.path.exists(target) and sec_name in reader.toc:
            with open(target, "wb") as out:
                out.write(reader.read_bytes(sec_name))
    for fn in ("tcm_graph.db", "libpoincare.so", "libphb_runtime.so", "libcnb_runtime.so", "libqi_sim.so", "libtropical_forge.so"):
        src, dst = os.path.join(weights_dir, fn), os.path.join(cache_dir, fn)
        if os.path.exists(src) and not os.path.exists(dst):
            os.symlink(src, dst)
    return cache_dir
