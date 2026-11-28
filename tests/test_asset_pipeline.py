#!/usr/bin/env python3
"""
test_asset_pipeline.py — end-to-end tests for the Importer Bridge + Vision Inspector.

Covers:
  * OBJ conversion: triangle counts, AABB, degenerate-face dropping
  * glTF conversion: accessor min/max bounds, skin joint extraction
  * GLB round trip: binary container parsing
  * Collision generation: box always correct; convex hull vs fallback
  * Manifest integrity: schema, sha1, file linkage
  * visual_validator: identical images → ssim ~1.0; different renders → lower score;
    silhouette IoU ordering; --check-silhouette-only on a synthetic render
  * install_importer --dry-run: no filesystem writes, exits 0
  * Bridge server: /queue, /ack, /result round trip on an ephemeral port

Run:  python3 tests/test_asset_pipeline.py
"""
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parent.parent
CONVERTER = REPO / "tools" / "importer-bridge" / "asset_converter.py"
INSTALLER = REPO / "tools" / "importer-bridge" / "install_importer.py"
VALIDATOR = REPO / "tools" / "vision-inspector" / "visual_validator.py"
CONVERTOR_DIR_IMPORT = REPO / "tools" / "importer-bridge"

sys.path.insert(0, str(CONVERTOR_DIR_IMPORT))
sys.path.insert(0, str(REPO / "tools" / "vision-inspector"))

import asset_converter  # noqa: E402
import visual_validator  # noqa: E402


def write_cube_obj(path: Path, size: float = 2.0) -> None:
    s = size / 2.0
    verts = [
        (-s, -s, -s), (s, -s, -s), (s, s, -s), (-s, s, -s),
        (-s, -s, s), (s, -s, s), (s, s, s), (-s, s, s),
    ]
    faces = [
        (1, 2, 3), (1, 3, 4),  # back
        (5, 7, 6), (5, 8, 7),  # front
        (1, 5, 6), (1, 6, 2),  # bottom
        (4, 3, 7), (4, 7, 8),  # top
        (1, 4, 8), (1, 8, 5),  # left
        (2, 6, 7), (2, 7, 3),  # right
    ]
    with open(path, "w") as fh:
        for v in verts:
            fh.write(f"v {v[0]} {v[1]} {v[2]}\n")
        for f in faces:
            fh.write(f"f {f[0]} {f[1]} {f[2]}\n")


def write_cube_obj_with_degenerate(path: Path) -> None:
    write_cube_obj(path)
    with open(path, "a") as fh:
        fh.write("f 1 1 2\n")  # degenerate — must be dropped


def write_min_gltf(path: Path) -> None:
    gltf = {
        "asset": {"version": "2.0", "generator": "test"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "CrateRoot", "mesh": 0, "skin": 0}],
        "meshes": [{
            "primitives": [{
                "attributes": {"POSITION": 0, "JOINTS_0": 1, "WEIGHTS_0": 2},
                "indices": 3,
            }],
        }],
        "skins": [{"joints": [0], "inverseBindMatrices": 4}],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": 8, "type": "VEC3", "min": [-1, -1, -1], "max": [1, 1, 1]},
            {"bufferView": 1, "componentType": 5123, "count": 8, "type": "VEC4"},
            {"bufferView": 2, "componentType": 5126, "count": 8, "type": "VEC4"},
            {"bufferView": 3, "componentType": 5125, "count": 36, "type": "SCALAR"},
            {"bufferView": 4, "componentType": 5126, "count": 1, "type": "MAT4"},
        ],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": 96},
            {"buffer": 0, "byteOffset": 96, "byteLength": 64},
            {"buffer": 0, "byteOffset": 160, "byteLength": 128},
            {"buffer": 0, "byteOffset": 288, "byteLength": 144},
            {"buffer": 0, "byteOffset": 432, "byteLength": 64},
        ],
        "buffers": [{"byteLength": 496, "uri": "data:application/octet-stream;base64," + __import__("base64").b64encode(b"\x00" * 496).decode()}],
    }
    path.write_text(json.dumps(gltf))


def write_min_glb(path: Path) -> None:
    json_chunk = json.dumps({
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "R", "mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3", "min": [0, 0, 0], "max": [1, 1, 1]},
            {"bufferView": 1, "componentType": 5125, "count": 3, "type": "SCALAR"},
        ],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": 36},
            {"buffer": 0, "byteOffset": 36, "byteLength": 12},
        ],
        "buffers": [{"byteLength": 48}],
    }).encode("utf-8")
    json_chunk += b" " * ((4 - len(json_chunk) % 4) % 4)
    bin_chunk = b"\x00" * 48
    total = 12 + 8 + len(json_chunk) + 8 + len(bin_chunk)
    glb = struct.pack("<III", 0x46546C67, 2, total)
    glb += struct.pack("<II", len(json_chunk), 0x4E4F534A) + json_chunk
    glb += struct.pack("<II", len(bin_chunk), 0x004E4942) + bin_chunk
    path.write_bytes(glb)


def solid_png(path: Path, color=(200, 30, 30, 255), size=(64, 64)) -> None:
    Image.new("RGBA", size, color).save(path)


def sphereish_png(path: Path, size=(128, 128)) -> None:
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    px = img.load()
    w, h = size
    cx, cy = w // 2, h // 2
    r = min(w, h) // 3
    for y in range(h):
        for x in range(w):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                px[x, y] = (220, 90, 40, 255)
    img.save(path)


UI_CONVERTER = REPO / "tools" / "ui-designer" / "convert.py"


def write_sample_layout(path: Path) -> None:
    layout = {
        "version": 1,
        "name": "TestHUD",
        "canvas": {"width": 1920, "height": 1080, "safeArea": True},
        "nodes": [
            {
                "id": "root", "type": "frame", "name": "HUDRoot",
                "rect": {"x": 0, "y": 0, "w": 1920, "h": 1080},
                "anchor": {"x": 0.5, "y": 0.5},
                "children": [
                    {"id": "hp", "type": "image", "name": "HealthBar",
                     "rect": {"x": 48, "y": 920, "w": 480, "h": 44},
                     "source": "rbxassetid://1", "nineSlice": [12, 12, 12, 12], "corner": 8,
                     "children": [
                         {"id": "fill", "type": "frame", "name": "Fill",
                          "rect": {"x": 6, "y": 6, "w": 468, "h": 32},
                          "fill": {"color": "#37d67a", "transparency": 0}, "corner": 6},
                         {"id": "lbl", "type": "text", "name": "Label",
                          "rect": {"x": 10, "y": 6, "w": 300, "h": 32},
                          "text": "100 / 100", "font": "GothamBold", "size": 22,
                          "fill": {"color": "#ffffff"}},
                     ]},
                ],
            }
        ],
    }
    path.write_text(json.dumps(layout))


class UIConverterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ui-convert-test-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_generated_luau_is_scale_based_and_anchored(self):
        layout = self.tmp / "hud.json"
        write_sample_layout(layout)
        out = self.tmp / "out"
        proc = subprocess.run(
            [sys.executable, str(UI_CONVERTER), str(layout), "--out", str(out)],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        luau = (out / "init.luau").read_text()
        self.assertIn("--!strict", luau)
        self.assertIn("UDim2.fromScale", luau)
        self.assertNotIn("fromOffset", luau)
        self.assertIn("Enum.ScaleType.NineSlice", luau)
        self.assertIn("UITextSizeConstraint", luau)
        self.assertIn('n_root.AnchorPoint = Vector2.new(0.5, 0.5)', luau)
        manifest = json.loads((out / "manifest.json").read_text())
        self.assertEqual(manifest["nodeCount"], 4)
        self.assertIsNone(manifest["parity"]["ssim"])


class ConverterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="bridge-test-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_obj_cube_counts_and_aabb(self):
        obj = self.tmp / "cube.obj"
        write_cube_obj(obj)
        parsed = asset_converter.parse_obj(obj)
        self.assertEqual(parsed["triangleCount"], 12)
        self.assertEqual(parsed["vertexCount"], 8)
        np.testing.assert_almost_equal(parsed["aabb"]["min"], [-1, -1, -1], decimal=6)
        np.testing.assert_almost_equal(parsed["aabb"]["max"], [1, 1, 1], decimal=6)

    def test_obj_degenerate_faces_dropped(self):
        obj = self.tmp / "cube_degen.obj"
        write_cube_obj_with_degenerate(obj)
        parsed = asset_converter.parse_obj(obj)
        self.assertEqual(parsed["triangleCount"], 12)
        self.assertGreaterEqual(parsed["degenerateTrianglesDropped"], 1)

    def test_gltf_accessor_bounds_and_skins(self):
        gltf = self.tmp / "rig.gltf"
        write_min_gltf(gltf)
        parsed = asset_converter.parse_gltf(gltf)
        self.assertEqual(parsed["triangleCount"], 12)  # 36 indices / 3
        self.assertEqual(parsed["aabb"]["min"], [-1.0, -1.0, -1.0])
        self.assertEqual(parsed["aabb"]["max"], [1.0, 1.0, 1.0])
        self.assertEqual(parsed["boneVertexGroups"]["JOINTS_0"], True)
        self.assertEqual(parsed["boneVertexGroups"]["WEIGHTS_0"], True)
        self.assertEqual(parsed["skins"][0]["jointNames"], ["CrateRoot"])

    def test_glb_parses(self):
        glb = self.tmp / "tri.glb"
        write_min_glb(glb)
        parsed = asset_converter.parse_gltf(glb)
        self.assertEqual(parsed["triangleCount"], 1)
        self.assertEqual(parsed["aabb"]["max"], [1.0, 1.0, 1.0])

    def test_convert_cli_emits_manifest_and_collision(self):
        obj = self.tmp / "crate.obj"
        write_cube_obj(obj)
        out = self.tmp / "out"
        proc = subprocess.run(
            [sys.executable, str(CONVERTER), "convert", str(obj), "--out", str(out), "--collision", "box"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        manifest = json.loads((out / "crate.manifest.json").read_text())
        self.assertEqual(manifest["triangles"], 12)
        self.assertFalse(manifest["overBudget"])
        self.assertEqual(manifest["collision"]["mode"], "box")
        collision = json.loads((out / "crate.collision.json").read_text())
        self.assertEqual(collision["type"], "box")
        np.testing.assert_almost_equal(collision["size"], [2, 2, 2], decimal=6)
        self.assertTrue((out / "crate.optimized.obj").exists())
        # artifact sha1 matches manifest
        import hashlib
        digest = hashlib.sha1((out / "crate.optimized.obj").read_bytes()).hexdigest()
        self.assertEqual(digest, manifest["artifactSha1"])

    def test_convex_hull_cube(self):
        obj = self.tmp / "cube.obj"
        write_cube_obj(obj)
        parsed = asset_converter.parse_obj(obj)
        hull, method = asset_converter.convex_hull_safe(parsed["vertices"])
        self.assertIn(method, ("scipy-quickhull", "box-fallback"))
        self.assertGreaterEqual(len(hull), 6)
        # Hull vertices must all come from (or lie within) the AABB
        for p in hull:
            self.assertTrue(all(-1.0001 <= c <= 1.0001 for c in p))

    def test_validate_manifest_ok(self):
        obj = self.tmp / "crate.obj"
        write_cube_obj(obj)
        out = self.tmp / "out"
        subprocess.run([sys.executable, str(CONVERTER), "convert", str(obj), "--out", str(out)],
                       capture_output=True, text=True, check=True)
        proc = subprocess.run([sys.executable, str(CONVERTER), "validate", str(out / "crate.manifest.json")],
                              capture_output=True, text=True)
        payload = json.loads(proc.stdout)
        self.assertTrue(payload["ok"])

    def test_bridge_server_roundtrip(self):
        bridge = self.tmp / "bridge"
        (bridge / "pending").mkdir(parents=True)
        # Seed the pending queue with a real conversion
        obj = self.tmp / "seed.obj"
        write_cube_obj(obj)
        env = dict(os.environ, ROBLOX_IMPORTER_BRIDGE=str(bridge))
        proc = subprocess.run([sys.executable, str(CONVERTER), "convert", str(obj), "--out", str(self.tmp / "out"), "--enqueue"],
                              capture_output=True, text=True, env=env)
        self.assertEqual(proc.returncode, 0, proc.stderr)

        # Start bridge on an ephemeral port
        import asset_converter as ac
        ac.BridgeHandler.bridge_dir = bridge
        server = ThreadingHTTPServer(("127.0.0.1", 0), ac.BridgeHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            import urllib.request
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/queue", timeout=5) as resp:
                queue = json.loads(resp.read())
            self.assertTrue(any(item.get("name") == "seed" for item in queue["items"]))
            manifest_id = next(item["id"] for item in queue["items"] if item.get("name") == "seed")

            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/ack",
                data=json.dumps({"id": manifest_id}).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                ack = json.loads(resp.read())
            self.assertTrue(ack["ok"])
            self.assertFalse(list((bridge / "pending").glob("*.manifest.json")))
            self.assertTrue(list((bridge / "completed").glob("*.manifest.json")))
        finally:
            server.shutdown()
            thread.join(timeout=5)


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="vision-test-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_ssim_identical_is_one(self):
        img = self.tmp / "a.png"
        sphereish_png(img)
        arr = visual_validator.load_rgb(img)
        result = visual_validator.score_ssim(arr, arr)
        self.assertGreater(result["ssim"], 0.99)

    def test_ssim_distinguishes_different_renders(self):
        img_a = self.tmp / "a.png"
        img_b = self.tmp / "b.png"
        sphereish_png(img_a)
        solid_png(img_b)
        a, b = visual_validator.load_rgb(img_a), visual_validator.load_rgb(img_b)
        if a.shape != b.shape:
            b = np.asarray(Image.open(img_b).convert("RGBA").resize((a.shape[1], a.shape[0]), Image.LANCZOS), dtype=np.float32) / 255.0
        same = visual_validator.score_ssim(a, a)["ssim"]
        diff = visual_validator.score_ssim(a, b)["ssim"]
        self.assertGreater(same, diff)

    def test_silhouette_iou_ordering(self):
        img_a = self.tmp / "a.png"
        img_b = self.tmp / "b.png"
        img_c = self.tmp / "c.png"
        sphereish_png(img_a)
        sphereish_png(img_b)  # identical content → IoU 1
        solid_png(img_c)      # full-frame foreground → very different IoU profile
        a, b, c = (visual_validator.load_rgb(p) for p in (img_a, img_b, img_c))
        r_same = visual_validator.score_silhouette(a, b)
        r_diff = visual_validator.score_silhouette(a, c)
        self.assertGreater(r_same["iou"], 0.95)
        self.assertLess(r_diff["iou"], r_same["iou"])

    def test_check_silhouette_only(self):
        img = self.tmp / "ok.png"
        sphereish_png(img)
        arr = visual_validator.load_rgb(img)
        ok = visual_validator.check_silhouette_only(arr)
        self.assertTrue(ok["ok"])
        empty = self.tmp / "empty.png"
        solid_png(empty, color=(0, 0, 0, 0))
        arr2 = visual_validator.load_rgb(empty)
        bad = visual_validator.check_silhouette_only(arr2)
        self.assertFalse(bad["ok"])

    def test_cli_report_written(self):
        img = self.tmp / "a.png"
        sphereish_png(img)
        report = self.tmp / "report.json"
        proc = subprocess.run(
            [sys.executable, str(VALIDATOR), "--baseline", str(img), "--candidate", str(img),
             "--mode", "ssim", "--report", str(report)],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(report.read_text())
        self.assertGreater(payload["ssim"], 0.99)
        self.assertTrue(payload["pass"])


class InstallerTests(unittest.TestCase):
    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory(prefix="installer-test-") as tmp:
            target = Path(tmp) / "bridge"
            proc = subprocess.run(
                [sys.executable, str(INSTALLER), "--bridge-dir", str(target), "--dry-run"],
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("dry run", proc.stdout.lower())
            self.assertFalse(target.exists(), "dry run must not create the bridge dir")

    def test_real_install_creates_layout(self):
        with tempfile.TemporaryDirectory(prefix="installer-test-") as tmp:
            target = Path(tmp) / "bridge"
            proc = subprocess.run(
                [sys.executable, str(INSTALLER), "--bridge-dir", str(target)],
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            for sub in ("pending", "completed", "logs"):
                self.assertTrue((target / sub).is_dir(), sub)
            config = json.loads((target / "config.json").read_text())
            self.assertEqual(config["port"], 45771)



class TextureGeneratorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="texture-test-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run(self, *args):
        proc = subprocess.run(
            [sys.executable, str(REPO / "tools/ui-designer/make_texture.py"), *args],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc

    def test_panel_geometry_and_alpha(self):
        out = self.tmp / "panel.png"
        self._run("panel", "--out", str(out), "--size", "128", "--radius", "20",
                  "--top", "#3a4150", "--bottom", "#232833", "--stroke", "#4a5364", "--stroke-width", "4")
        img = Image.open(out).convert("RGBA")
        self.assertEqual(img.size, (128, 128))
        self.assertEqual(img.getpixel((0, 0))[3], 0)          # outside rounded corner is transparent
        self.assertEqual(img.getpixel((64, 64))[3], 255)      # center opaque
        top = img.getpixel((64, 8))
        bottom = img.getpixel((64, 120))
        self.assertGreater(top[0], bottom[0])                 # gradient: top lighter than bottom

    def test_button_states_emit_triple(self):
        out_dir = self.tmp / "btns"
        self._run("button-states", "--out-dir", str(out_dir), "--prefix", "ability", "--size", "64")
        for state in ("normal", "hover", "pressed"):
            img = Image.open(out_dir / f"ability_{state}.png").convert("RGBA")
            self.assertEqual(img.size, (64, 64))

    def test_noise_is_deterministic_per_seed(self):
        a, b, c = (self.tmp / name for name in ("a.png", "b.png", "c.png"))
        self._run("noise", "--out", str(a), "--size", "64", "--seed", "42")
        self._run("noise", "--out", str(b), "--size", "64", "--seed", "42")
        self._run("noise", "--out", str(c), "--size", "64", "--seed", "43")
        self.assertEqual(a.read_bytes(), b.read_bytes())
        self.assertNotEqual(a.read_bytes(), c.read_bytes())

    def test_glow_center_brighter_than_edge(self):
        out = self.tmp / "glow.png"
        self._run("glow", "--out", str(out), "--size", "64", "--color", "#ffd24a")
        img = Image.open(out).convert("RGBA")
        self.assertGreater(img.getpixel((32, 32))[3], img.getpixel((2, 2))[3])

    def test_vignette_edge_darker_than_center(self):
        out = self.tmp / "vignette.png"
        self._run("vignette", "--out", str(out), "--size", "64", "--strength", "0.8")
        img = Image.open(out).convert("RGBA")
        self.assertLessEqual(img.getpixel((32, 32))[3], img.getpixel((1, 1))[3])

    def test_scanlines_rows(self):
        out = self.tmp / "scan.png"
        self._run("scanlines", "--out", str(out), "--size", "16", "--period", "4", "--alpha", "0.5")
        img = Image.open(out).convert("RGBA")
        self.assertGreater(img.getpixel((0, 0))[3], 0)
        self.assertEqual(img.getpixel((0, 2))[3], 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
