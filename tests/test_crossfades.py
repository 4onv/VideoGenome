"""Verify mixed cuts and crossfades against decoded video frames."""
from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from videogenome.render import _assemble, _segment_effects


@unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required")
class CrossfadeTests(unittest.TestCase):
    def test_adjacent_crossfades_after_a_cut_keep_their_frame_positions(self) -> None:
        # At 30 fps the Matroska intermediates round timestamps to milliseconds.
        # The second and third shots include six extra frames for the overlap.
        fps, length, handle = 30, 18, 6
        colours = ["black", "red", "lime", "blue", "white"]
        plan = {
            "output": {"fps": fps}, "total_frames": len(colours) * length,
            "segments": [{"shot_id": name, "start_frame": i * length, "end_frame": (i + 1) * length}
                         for i, name in enumerate(colours)],
            "picture": {"transitions": [{"kind": "crossfade", "from_shot": name, "duration_frames": handle}
                                        for name in ("red", "lime")]},
        }
        effects = _segment_effects(plan)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            clips = []
            for name, effect in zip(colours, effects):
                clip = root / f"{name}.mkv"
                subprocess.run([
                    "ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c={name}:s=64x64:r={fps}",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                    "-t", str((length + effect["handle"]) / fps), "-c:v", "ffv1", "-c:a", "pcm_s16le", str(clip),
                ], check=True)
                clips.append(clip)
            video = root / "assembled.mkv"
            _assemble(plan, clips, effects, video, root)
            pixels = subprocess.check_output([
                "ffmpeg", "-v", "error", "-i", str(video), "-an", "-vf", "scale=1:1",
                "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
            ])

        self.assertEqual(len(pixels), plan["total_frames"] * 3)
        for frame, expected in ((17, (0, 0, 0)), (18, (255, 0, 0)), (39, (128, 128, 0)),
                                (42, (0, 255, 0)), (57, (0, 128, 128)), (60, (0, 0, 255)), (72, (255, 255, 255))):
            with self.subTest(frame=frame):
                observed = tuple(pixels[3 * frame:3 * frame + 3])
                for actual, want in zip(observed, expected):
                    self.assertAlmostEqual(actual, want, delta=12, msg=f"{observed} vs {expected}")
