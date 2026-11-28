#!/usr/bin/env python3
"""
asset_converter.py — Mini Blender exports → Roblox-compatible asset packages.

Pipeline:
  1. Parse the export (OBJ natively, glTF/GLB natively via JSON + BIN chunk decoding,
     FBX best-effort: ASCII FBX vertex arrays are scanned; binary FBX is copied through
     un-analyzed with a loud warning — export glTF or OBJ when possible).
  2. Optimize: drop degenerate triangles, normalize precision, enforce the per-class
     polygon budget (default gate: 20,000 tris — override with --budget CLASS).
  3. Collision model:
       box    — axis-aligned bounding box (always emitted; dims + 8 corners)
       convex — convex hull of the vertex cloud (QuickHull; falls back to box)
       mesh   — reference to the full triangle list (for PreciseConvexDecomposition)
  4. Bone/vertex groups: glTF skins are preserved and recorded (joint names, counts,
     JOINTS_0/WEIGHTS_0 presence) so the Studio plugin and manifest consumers keep them.
  5. Emit <name>.optimized.*, <name>.collision.json, <name>.manifest.json.

Bridge server mode (`serve`) exposes the pending queue over loopback HTTP so the Studio
plugin (ImporterPlugin.server.luau) can poll without filesystem access:

  GET  /queue            → {"items": [manifest, ...]}
  GET  /file/<id>        → raw bytes of the asset file for a manifest entry
  POST /ack              → {"id": "<manifest-id>"} marks the item importing → completed
  POST /result           → {"id": ..., "ok": true|false, "message": "..."} writes result.json

Stdlib + numpy (numpy only for the convex hull; absent numpy → box collision fallback).
"""
import argparse
import base64
import json
import math
import os
import re
import shutil
import struct
import sys
import time
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    import numpy as np
    HAVE_NUMPY = True
except Exception:  # pragma: no cover - environment without numpy
    HAVE_NUMPY = False

BRIDGE_DIR = Path(os.environ.get("ROBLOX_IMPORTER_BRIDGE", Path.home() / ".roblox_importer_bridge"))

TRI_BUDGETS = {
    "accessory": 2_000,
    "weapon": 4_000,
    "prop-small": 1_000,
    "prop-large": 8_000,
    "head": 10_000,
    "meshpart": 20_000,
}

# ---------------------------------------------------------------- utilities

def _sha1_file(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _aabb_of(points):
    mins = [math.inf, math.inf, math.inf]
    maxs = [-math.inf, -math.inf, -math.inf]
    for p in points:
        for i in range(3):
            if p[i] < mins[i]:
                mins[i] = p[i]
            if p[i] > maxs[i]:
                maxs[i] = p[i]
    return mins, maxs


def _aabb_to_collision(name: str, mins, maxs) -> dict:
    size = [maxs[i] - mins[i] for i in range(3)]
    center = [(mins[i] + maxs[i]) / 2 for i in range(3)]
    corners = [
        [x, y, z]
        for x in (mins[0], maxs[0])
        for y in (mins[1], maxs[1])
        for z in (mins[2], maxs[2])
    ]
    return {
        "name": name,
        "type": "box",
        "size": [round(v, 6) for v in size],
        "center": [round(v, 6) for v in center],
        "corners": [[round(c, 6) for c in corner] for corner in corners],
    }


# ---------------------------------------------------------------- OBJ

def parse_obj(path: Path) -> dict:
    vertices, normals, texcoords = [], [], []
    faces = []
    degenerate = 0
    current_group = "default"
    groups: dict[str, int] = {}

    with open(path, "r", encoding="utf-8", errors="ignore") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            tag = parts[0]
            try:
                if tag == "v":
                    vertices.append([float(parts[1]), float(parts[2]), float(parts[3])])
                elif tag == "vn":
                    normals.append([float(parts[1]), float(parts[2]), float(parts[3])])
                elif tag == "vt":
                    texcoords.append([float(parts[1]), float(parts[2])])
                elif tag in ("o", "g"):
                    current_group = parts[1] if len(parts) > 1 else "default"
                elif tag == "f":
                    idxs = []
                    for tok in parts[1:]:
                        vi = tok.split("/")[0]
                        i = int(vi)
                        i = i - 1 if i > 0 else len(vertices) + i  # OBJ is 1-based; negatives = relative
                        idxs.append(i)
                    # Triangulate fan-style; drop degenerate triangles
                    for k in range(1, len(idxs) - 1):
                        tri = (idxs[0], idxs[k], idxs[k + 1])
                        a, b, c = (vertices[tri[0]], vertices[tri[1]], vertices[tri[2]])
                        ab = [b[i] - a[i] for i in range(3)]
                        ac = [c[i] - a[i] for i in range(3)]
                        cross = [ab[1]*ac[2] - ab[2]*ac[1], ab[2]*ac[0] - ab[0]*ac[2], ab[0]*ac[1] - ab[1]*ac[0]]
                        if sum(v*v for v in cross) < 1e-12:
                            degenerate += 1
                            continue
                        faces.append(tri)
                        groups[current_group] = groups.get(current_group, 0) + 1
            except (ValueError, IndexError):
                # Corrupt line: skip, count it, keep going.
                degenerate += 1
                continue

    mins, maxs = _aabb_of(vertices) if vertices else ([0, 0, 0], [0, 0, 0])
    return {
        "format": "obj",
        "vertices": vertices,
        "vertexCount": len(vertices),
        "triangleCount": len(faces),
        "triangles": faces,
        "degenerateTrianglesDropped": degenerate,
        "groups": groups,
        "skins": [],
        "aabb": {"min": mins, "max": maxs},
    }


def write_optimized_obj(parsed: dict, dest: Path) -> None:
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write("# optimized by asset_converter.py\n")
        for v in parsed["vertices"]:
            fh.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
        for tri in parsed["triangles"]:
            fh.write(f"f {tri[0] + 1} {tri[1] + 1} {tri[2] + 1}\n")


# ---------------------------------------------------------------- glTF / GLB

_COMPONENT_FMT = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
_COMPONENT_SIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
_TYPE_COUNT = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}


def _load_gltf(path: Path):
    """Returns (gltf_dict, binary_blob_or_None)."""
    if path.suffix.lower() == ".glb":
        data = path.read_bytes()
        if len(data) < 12:
            raise ValueError("GLB too small")
        magic, _version, _length = struct.unpack_from("<III", data, 0)
        if magic != 0x46546C67:  # 'glTF'
            raise ValueError("not a GLB (magic mismatch)")
        offset = 12
        gltf = None
        bin_blob = None
        while offset + 8 <= len(data):
            chunk_len, chunk_type = struct.unpack_from("<II", data, offset)
            offset += 8
            chunk = data[offset:offset + chunk_len]
            offset += chunk_len
            if chunk_type == 0x4E4F534A:  # JSON
                gltf = json.loads(chunk.decode("utf-8"))
            elif chunk_type == 0x004E4942:  # BIN
                bin_blob = chunk
        if gltf is None:
            raise ValueError("GLB missing JSON chunk")
        return gltf, bin_blob
    gltf = json.loads(path.read_text(encoding="utf-8"))
    return gltf, None


def parse_gltf(path: Path) -> dict:
    resolve_dir = path.parent
    gltf, blob = _load_gltf(path)

    # Resolve external buffers if any
    if blob is None:
        for buf in gltf.get("buffers", []):
            uri = buf.get("uri", "")
            if uri.startswith("data:"):
                buf["_blob"] = base64.b64decode(uri.split(",", 1)[1])
            else:
                buf["_blob"] = (resolve_dir / uri).read_bytes()
        # Patch accessor reader: easiest is to concatenate per-buffer reads on demand.
        def blob_for(buffer_index, acc_bv):
            return gltf["buffers"][buffer_index]["_blob"]
        # Simplest correct approach: walk accessors via their own buffer blob.
        return _parse_gltf_walk(gltf, lambda bv: gltf["buffers"][bv["buffer"]]["_blob"])
    return _parse_gltf_walk(gltf, lambda bv: blob)


def _parse_gltf_walk(gltf, blob_for):
    accessor_cache = {}

    def accessor(i):
        if i in accessor_cache:
            return accessor_cache[i]
        acc = gltf["accessors"][i]
        blob = blob_for(gltf["bufferViews"][acc["bufferView"]]) if acc.get("bufferView") is not None else None
        comp_type = acc["componentType"]
        elem_count = _TYPE_COUNT[acc["type"]]
        fmt = _COMPONENT_FMT[comp_type]
        comp_size = _COMPONENT_SIZE[comp_type]
        if blob is None:
            data = [[0.0] * elem_count for _ in range(acc["count"])]
        else:
            bv = gltf["bufferViews"][acc["bufferView"]]
            start = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            stride = bv.get("byteStride") or comp_size * elem_count
            try:
                data = [list(struct.unpack_from("<" + fmt * elem_count, blob, start + j * stride)) for j in range(acc["count"])]
            except struct.error:
                # Truncated/corrupt buffer view — report instead of crashing.
                data = []
                acc["_unreadable"] = True
        accessor_cache[i] = data
        return data

    # Positions + bounds: use accessor min/max when present (fast path)
    positions = []
    mins = [math.inf, math.inf, math.inf]
    maxs = [-math.inf, -math.inf, -math.inf]
    triangle_count = 0
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            pos_acc_idx = prim.get("attributes", {}).get("POSITION")
            if pos_acc_idx is None:
                continue
            acc = gltf["accessors"][pos_acc_idx]
            if "min" in acc and "max" in acc:
                amin, amax = acc["min"], acc["max"]
                for i in range(3):
                    mins[i] = min(mins[i], amin[i])
                    maxs[i] = max(maxs[i], amax[i])
            else:
                data = accessor(pos_acc_idx)
                for p in data:
                    for i in range(3):
                        mins[i] = min(mins[i], p[i])
                        maxs[i] = max(maxs[i], p[i])
            idx_acc = prim.get("indices")
            if idx_acc is not None:
                triangle_count += gltf["accessors"][idx_acc]["count"] // 3
            else:
                triangle_count += acc["count"] // 3
    if positions == []:  # gather vertex cloud only when min/max missing entirely is fine
        pass

    # Vertex cloud for hull computation — only POSITION data
    vertex_cloud = []
    if not (math.inf in mins):
        for mesh in gltf.get("meshes", []):
            for prim in mesh.get("primitives", []):
                pos_acc_idx = prim.get("attributes", {}).get("POSITION")
                if pos_acc_idx is not None:
                    vertex_cloud.extend(accessor(pos_acc_idx))
    else:
        mins, maxs = [0, 0, 0], [0, 0, 0]

    # Skins → bone vertex groups
    skins = []
    for skin in gltf.get("skins", []):
        joints = skin.get("joints", [])
        joint_names = []
        nodes = gltf.get("nodes", [])
        for j in joints:
            node = nodes[j] if j < len(nodes) else {}
            joint_names.append(node.get("name", f"joint_{j}"))
        skins.append({
            "jointCount": len(joints),
            "jointNames": joint_names,
            "inverseBindMatrices": skin.get("inverseBindMatrices") is not None,
        })

    has_weights = any(
        prim.get("attributes", {}).get("WEIGHTS_0") is not None
        for mesh in gltf.get("meshes", []) for prim in mesh.get("primitives", [])
    )
    has_joints = any(
        prim.get("attributes", {}).get("JOINTS_0") is not None
        for mesh in gltf.get("meshes", []) for prim in mesh.get("primitives", [])
    )

    return {
        "format": "gltf",
        "vertices": vertex_cloud,
        "vertexCount": len(vertex_cloud),
        "triangleCount": int(triangle_count),
        "triangles": None,  # indices preserved verbatim in the copied file
        "degenerateTrianglesDropped": 0,
        "groups": {},
        "skins": skins,
        "boneVertexGroups": {"JOINTS_0": has_joints, "WEIGHTS_0": has_weights},
        "aabb": {"min": [float(v) for v in mins], "max": [float(v) for v in maxs]},
    }


# ---------------------------------------------------------------- FBX (best effort)

def parse_fbx_ascii(path: Path) -> dict | None:
    text = path.read_text(encoding="utf-8", errors="ignore")
    if "FBXHeaderExtension" not in text and not text.lstrip().startswith("; FBX"):
        return None  # binary FBX or not FBX
    vert_match = re.search(r"Vertices:\s*\*?\d+\s*\{[^}]*a:\s*([\d\-.,eE\s]+)", text, re.S)
    poly_match = re.search(r"PolygonVertexIndex:\s*\*?\d+\s*\{[^}]*a:\s*([\d\-.,eE\s]+)", text, re.S)
    vertices, tris = [], 0
    if vert_match:
        nums = [float(x) for x in re.split(r"[,\s]+", vert_match.group(1).strip()) if x]
        vertices = [nums[i:i + 3] for i in range(0, len(nums) - 2, 3)]
    if poly_match:
        idx = [int(float(x)) for x in re.split(r"[,\s]+", poly_match.group(1).strip()) if x]
        polygon = []
        for raw in idx:
            if raw < 0:
                polygon.append(-raw - 1)
                # close polygon, fan triangulate
                for k in range(1, len(polygon) - 1):
                    tris += 1
                polygon = []
            else:
                polygon.append(raw)
    mins, maxs = _aabb_of(vertices) if vertices else ([0, 0, 0], [0, 0, 0])
    return {
        "format": "fbx-ascii",
        "vertices": vertices,
        "vertexCount": len(vertices),
        "triangleCount": tris,
        "triangles": None,
        "degenerateTrianglesDropped": 0,
        "groups": {},
        "skins": [],
        "aabb": {"min": mins, "max": maxs},
        "note": "ASCII FBX analyzed best-effort; prefer glTF/OBJ for full fidelity.",
    }

# ---------------------------------------------------------------- convex hull (scipy with AABB fallback)

def convex_hull(points):
    """Returns (hull_vertices, method). Uses scipy.spatial.ConvexHull when available."""
    if not HAVE_NUMPY:
        raise RuntimeError("numpy unavailable for convex hull")
    pts = np.asarray(points, dtype=np.float64)
    if len(pts) < 4:
        raise RuntimeError("need at least 4 points for a 3D hull")
    try:
        from scipy.spatial import ConvexHull  # type: ignore
        hull = ConvexHull(pts)
        hull_points = pts[hull.vertices]
        return [p.tolist() for p in hull_points], "scipy-quickhull"
    except ImportError:
        pass
    except Exception as exc:
        raise RuntimeError(f"convex hull failed: {exc}")
    # Fallback: no scipy — return the extreme corner set (AABB). Correct but conservative.
    mins, maxs = _aabb_of(points)
    corners = [[x, y, z] for x in (mins[0], maxs[0]) for y in (mins[1], maxs[1]) for z in (mins[2], maxs[2])]
    return corners, "box-fallback"


def convex_hull_safe(points):
    try:
        hull, method = convex_hull(points)
        return hull, method
    except Exception:
        mins, maxs = _aabb_of(points)
        corners = [[x, y, z] for x in (mins[0], maxs[0]) for y in (mins[1], maxs[1]) for z in (mins[2], maxs[2])]
        return corners, "box-fallback"


# ---------------------------------------------------------------- conversion

def analyze(path: Path) -> dict:
    suffix = path.suffix.lower()
    if suffix == ".obj":
        return parse_obj(path)
    if suffix in (".gltf", ".glb"):
        return parse_gltf(path)
    if suffix == ".fbx":
        parsed = parse_fbx_ascii(path)
        if parsed is None:
            # Binary FBX: cannot analyze with stdlib. Copy through, mark unverified.
            return {
                "format": "fbx-binary",
                "vertices": [],
                "vertexCount": None,
                "triangleCount": None,
                "triangles": None,
                "degenerateTrianglesDropped": 0,
                "groups": {},
                "skins": [],
                "aabb": None,
                "note": "Binary FBX is copied un-analyzed. Export glTF/OBJ for full validation.",
            }
        return parsed
    raise ValueError(f"unsupported format: {suffix} (expected .obj, .gltf, .glb, .fbx)")


def build_collision(name: str, parsed: dict, mode: str) -> dict:
    aabb = parsed.get("aabb")
    mins, maxs = (aabb["min"], aabb["max"]) if aabb else ([0, 0, 0], [0, 0, 0])
    box = _aabb_to_collision(name, mins, maxs)
    box["name"] = name

    if mode == "box":
        return box

    hull_payload = None
    if mode in ("convex", "auto") and parsed.get("vertices"):
        verts = parsed["vertices"]
        if len(verts) > 20000:
            # Downsample for hull computation; keeps collision computation sub-second.
            step = math.ceil(len(verts) / 20000)
            verts = verts[::step]
        hull_pts, method = convex_hull_safe(verts)
        hull_payload = {
            "name": name,
            "type": "convex",
            "method": method,
            "vertexCount": len(hull_pts),
            "vertices": [[round(v, 6) for v in p] for p in hull_pts],
            "aabb": box,
        }
        if mode == "auto":
            if METHOD_IS_FALLBACK(method) or (len(hull_pts) < 8):
                return box
        return hull_payload

    if mode == "mesh":
        tris = parsed.get("triangleCount")
        return {
            "name": name,
            "type": "mesh",
            "triangleCount": tris,
            "note": "Full triangle list referenced; use Enum.CollisionFidelity.PreciseConvexDecomposition or MeshCollisionFidelity in Studio.",
            "aabb": box,
        }
    return box


def METHOD_IS_FALLBACK(method: str) -> bool:
    return method == "box-fallback"


def convert(args) -> int:
    src = Path(args.input)
    if not src.exists():
        print(json.dumps({"ok": False, "error": f"input not found: {src}"}))
        return 2
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    name = args.name or src.stem
    budget = TRI_BUDGETS[args.budget]

    parsed = analyze(src)

    # Optimized output artifact
    optimized_name = None
    if parsed["format"] == "obj":
        optimized_name = f"{name}.optimized.obj"
        write_optimized_obj(parsed, out_dir / optimized_name)
    else:
        optimized_name = f"{name}{src.suffix.lower()}"
        shutil.copy2(src, out_dir / optimized_name)

    collision = build_collision(name, parsed, args.collision)
    collision_path = out_dir / f"{name}.collision.json"
    collision_path.write_text(json.dumps(collision, indent=2) + "\n", encoding="utf-8")

    tris = parsed.get("triangleCount")
    over_budget = isinstance(tris, int) and tris > budget

    manifest = {
        "id": hashlib.sha1(f"{name}-{_sha1_file(src)}".encode()).hexdigest()[:16],
        "name": name,
        "type": args.asset_type,
        "source": str(src),
        "sourceSha1": _sha1_file(src),
        "format": parsed["format"],
        "artifact": optimized_name,
        "artifactSha1": _sha1_file(out_dir / optimized_name),
        "triangles": tris,
        "triangleBudget": budget,
        "overBudget": over_budget,
        "degenerateTrianglesDropped": parsed.get("degenerateTrianglesDropped"),
        "vertexCount": parsed.get("vertexCount"),
        "vertexColorAssumed": args.vertex_colors,
        "aabb": parsed.get("aabb"),
        "groups": parsed.get("groups", {}),
        "boneVertexGroups": parsed.get("boneVertexGroups"),
        "skins": parsed.get("skins", []),
        "collision": {
            "mode": collision["type"],
            "file": collision_path.name,
            "method": collision.get("method"),
        },
        "scale": args.scale,
        "assumeUpright": True,
        "qa": {
            "status": "pending",
            "requiredAngles": ["front", "side", "perspective"],
            "note": "Run vision-qa-verification before import. See skills/03-mini-blender-pipeline/vision-qa-verification.md",
        },
        "createdAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "converterVersion": 1,
    }
    manifest_path = out_dir / f"{name}.manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # Enqueue for the bridge when asked (Studio polls <bridge>/pending)
    if args.enqueue:
        pending = Path(os.environ.get("ROBLOX_IMPORTER_BRIDGE", BRIDGE_DIR)) / "pending"
        pending.mkdir(parents=True, exist_ok=True)
        art = out_dir / optimized_name
        shutil.copy2(art, pending / optimized_name)
        (pending / f"{name}.manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    result = {
        "ok": not over_budget,
        "manifest": str(manifest_path),
        "optimized": str(out_dir / optimized_name),
        "collision": str(collision_path),
        "triangles": tris,
        "overBudget": over_budget,
    }
    if parsed.get("note"):
        result["note"] = parsed["note"]
    print(json.dumps(result, indent=2))
    return 0 if not over_budget else 3


# ---------------------------------------------------------------- bridge server

class BridgeHandler(BaseHTTPRequestHandler):
    bridge_dir: Path = BRIDGE_DIR

    def _send_json(self, code: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _logline(self, msg: str):
        try:
            log = self.bridge_dir / "logs" / "bridge.log"
            log.parent.mkdir(parents=True, exist_ok=True)
            with open(log, "a", encoding="utf-8") as fh:
                fh.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}\n")
        except OSError:
            pass

    def log_message(self, fmt, *args):  # silence default stderr spam; we log to file
        self._logline("HTTP " + (fmt % args))

    def do_GET(self):
        if self.path == "/health":
            return self._send_json(200, {"ok": True, "service": "importer-bridge"})
        if self.path == "/queue":
            pending = self.bridge_dir / "pending"
            items = []
            if pending.is_dir():
                for mf in sorted(pending.glob("*.manifest.json")):
                    try:
                        manifest = json.loads(mf.read_text(encoding="utf-8"))
                        artifact = pending / manifest.get("artifact", "")
                        manifest["artifactExists"] = artifact.exists()
                        manifest["manifestFile"] = mf.name
                        items.append(manifest)
                    except (json.JSONDecodeError, OSError) as exc:
                        items.append({"manifestFile": mf.name, "error": str(exc)})
            return self._send_json(200, {"items": items})
        m = re.match(r"^/file/([A-Za-z0-9_.\-]+)$", self.path)
        if m:
            target = self.bridge_dir / "pending" / m.group(1)
            if not target.exists():
                target = self.bridge_dir / "completed" / m.group(1)
            if not target.exists():
                return self._send_json(404, {"error": "not found"})
            data = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        return self._send_json(404, {"error": "unknown route"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            return self._send_json(400, {"error": "invalid JSON body"})

        if self.path == "/ack":
            item_id = str(payload.get("id", ""))
            if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,128}", item_id):
                return self._send_json(400, {"error": "bad id"})
            moved = 0
            pending = self.bridge_dir / "pending"
            completed = self.bridge_dir / "completed"
            completed.mkdir(parents=True, exist_ok=True)
            # Match pending manifests by their content id (filename is <name>.manifest.json)
            artifacts_to_move: list[Path] = []
            for mf in list(pending.glob("*.manifest.json")) if pending.is_dir() else []:
                try:
                    manifest = json.loads(mf.read_text(encoding="utf-8"))
                except (json.JSONDecodeError, OSError):
                    continue
                if str(manifest.get("id")) == item_id:
                    artifact = pending / str(manifest.get("artifact", ""))
                    if artifact.exists():
                        artifacts_to_move.append(artifact)
                    artifacts_to_move.append(mf)
            for f in artifacts_to_move:
                shutil.move(str(f), str(completed / f.name))
                moved += 1
            self._logline(f"ack {item_id} moved={moved}")
            return self._send_json(200, {"ok": True, "moved": moved})

        if self.path == "/result":
            item_id = str(payload.get("id", "unknown"))
            completed = self.bridge_dir / "completed"
            completed.mkdir(parents=True, exist_ok=True)
            (completed / f"result-{item_id}.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
            self._logline(f"result {item_id} ok={payload.get('ok')}")
            return self._send_json(200, {"ok": True})

        return self._send_json(404, {"error": "unknown route"})


def serve(args) -> int:
    bridge_dir = Path(args.bridge_dir)
    for sub in ("pending", "completed", "logs", "staging"):
        (bridge_dir / sub).mkdir(parents=True, exist_ok=True)
    BridgeHandler.bridge_dir = bridge_dir
    server = ThreadingHTTPServer(("127.0.0.1", args.port), BridgeHandler)
    print(json.dumps({"ok": True, "listening": f"127.0.0.1:{args.port}", "bridgeDir": str(bridge_dir)}))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
    return 0


# ---------------------------------------------------------------- CLI

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    c = sub.add_parser("convert", help="analyze + optimize an export and emit a manifest")
    c.add_argument("input")
    c.add_argument("--out", default="build", help="output directory (default: build/)")
    c.add_argument("--name", default=None, help="asset name (default: input stem)")
    c.add_argument("--collision", choices=["box", "convex", "mesh", "auto"], default="auto")
    c.add_argument("--budget", choices=list(TRI_BUDGETS), default="meshpart")
    c.add_argument("--asset-type", default="mesh", choices=["mesh", "animation", "texture", "vfx-mesh"])
    c.add_argument("--vertex-colors", action="store_true")
    c.add_argument("--scale", type=float, default=0.01, help="Mini Blender→Roblox scale factor (FBX default 0.01)")
    c.add_argument("--enqueue", action="store_true", help="copy artifacts into the bridge pending queue")
    c.set_defaults(func=convert)

    v = sub.add_parser("validate", help="sanity-check a manifest")
    v.add_argument("manifest")
    v.set_defaults(func=lambda a: validate_manifest(a))

    s = sub.add_parser("serve", help="run the loopback bridge HTTP server for Studio")
    s.add_argument("--port", type=int, default=45771)
    s.add_argument("--bridge-dir", default=str(BRIDGE_DIR))
    s.set_defaults(func=serve)

    args = parser.parse_args()
    return args.func(args)


def validate_manifest(args) -> int:
    path = Path(args.manifest)
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 2
    required = ["id", "name", "format", "artifact", "collision", "qa"]
    missing = [k for k in required if k not in manifest]
    collisions = Path(args.manifest).parent / manifest.get("collision", {}).get("file", "")
    ok = not missing and (collisions.exists() or manifest["collision"].get("mode") is not None)
    print(json.dumps({"ok": ok, "missing": missing, "collisionFile": str(collisions)}))
    return 0 if ok else 3


if __name__ == "__main__":
    sys.exit(main())
