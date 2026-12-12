import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT / "frames"
DIRECTIONS = ("left", "right")


def setUpModule():
    global SCRATCH
    directory = tempfile.TemporaryDirectory(prefix="sprite-motion.")
    unittest.addModuleCleanup(directory.cleanup)
    SCRATCH = Path(directory.name).resolve(strict=True)


def limit_output_file_size():
    import resource
    import signal

    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
    resource.setrlimit(resource.RLIMIT_FSIZE, (64, 64))


class MotionReview(unittest.TestCase):
    def command(self, script, *args, status=0, preexec_fn=None):
        run = subprocess.run(
            [sys.executable, "-B", ROOT / script, *args],
            cwd=SCRATCH,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=30,
            preexec_fn=preexec_fn,
        )
        self.assertEqual(run.returncode, status, run.stdout)
        return run.stdout

    def check(self, group, status=0):
        return self.command("contact-sheet.py", "check", group, status=status)

    def test_invalid_png_content(self):
        frames = shutil.copytree(FRAMES, SCRATCH / "invalid png")
        path = frames / "steady/left/0.png"
        original = path.read_bytes()
        # The four bytes before IEND's length are the final IDAT checksum.
        bad_crc = bytearray(original)
        bad_crc[-13] ^= 1
        with Image.open(path) as first, Image.open(frames / "steady/left/1.png") as second:
            first.save(path.with_suffix(".apng"), format="PNG", save_all=True,
                       append_images=[second.copy()])
        for label, data in (("bad data checksum", bad_crc),
                            ("missing ending", original[:-12]),
                            ("truncated ending", original[:-1]),
                            ("duplicate ending", original + original[-12:]),
                            ("multiple frames", path.with_suffix(".apng").read_bytes()),
                            ("another format", b"P6\n24 24\n255\n" + bytes(24 * 24 * 3))):
            with self.subTest(label=label):
                path.write_bytes(data)
                self.assertIn("INPUT", self.check(frames / "steady", status=2))
                output = SCRATCH / "invalid-sheet.png"
                message = self.command("contact-sheet.py", "sheet", frames, output, status=2)
                self.assertIn("INPUT", message)
                self.assertFalse(output.exists())

    def test_mirror_ignores_only_invisible_color(self):
        group = shutil.copytree(FRAMES / "steady", SCRATCH / "transparent")
        path = group / "left/0.png"
        with Image.open(path) as source:
            image = source.copy()
        image.putpixel((0, 0), (12, 34, 56, 0))
        image.save(path)
        self.assertIn("PASS", self.check(group))
        image.putpixel((0, 0), (12, 34, 56, 1))
        image.save(path)
        self.assertIn("MIRROR left 0", self.check(group, status=1))

    def test_sheet_preserves_its_input(self):
        frames = shutil.copytree(FRAMES, SCRATCH / "preserve frames")
        source = frames / "slide/left/5.png"
        original = source.read_bytes()
        alias = SCRATCH / "linked frame.png"
        alias.symlink_to(source)
        for output in (source, alias):
            with self.subTest(output=output):
                message = self.command("contact-sheet.py", "sheet", frames, output, status=2)
                self.assertIn("INPUT", message)
                self.assertEqual(source.read_bytes(), original)

    def test_reject_named_pipe_input_and_output(self):
        frames = shutil.copytree(FRAMES, SCRATCH / "pipe frame")
        path = frames / "steady/right/0.png"
        path.unlink()
        os.mkfifo(path)
        self.assertIn("INPUT", self.check(frames / "steady", status=2))
        message = self.command("contact-sheet.py", "sheet", frames, SCRATCH / "pipe.png", status=2)
        self.assertIn("INPUT", message)
        message = self.command("contact-sheet.py", "sheet", FRAMES, path, status=2)
        self.assertIn("regular output file", message)
        self.assertTrue(path.is_fifo())

    def test_sheet_failed_write_can_be_retried(self):
        folder = SCRATCH / "replace sheet"
        folder.mkdir()
        target = folder / "existing.png"
        target.write_bytes(b"previous output")
        target.chmod(0o640)
        alias = folder / "sheet link.png"
        alias.symlink_to(target)
        args = ("contact-sheet.py", "sheet", FRAMES, alias)
        self.assertIn("INPUT", self.command(*args, status=2, preexec_fn=limit_output_file_size))
        self.assertEqual(target.read_bytes(), b"previous output")
        self.assertCountEqual(folder.iterdir(), [target, alias])
        self.command(*args)
        self.assertTrue(alias.is_symlink())
        self.assertEqual(target.stat().st_mode & 0o777, 0o640)
        with Image.open(target) as sheet:
            self.assertEqual(sheet.format, "PNG")
            sheet.verify()

    def test_steady_walk(self):
        self.assertIn("PASS", self.check(FRAMES / "steady"))

    def test_reversed_timing(self):
        output = self.check(FRAMES / "reversed", status=1)
        self.assertIn("ORDER left 5->0", output)
        findings = output.splitlines()[:-1]
        self.assertEqual(len(findings), 14)
        for kind, count in (("ORDER left", 6), ("SLIDE left", 4), ("MIRROR left", 4)):
            self.assertEqual(sum(line.startswith(kind) for line in findings), count)

    def test_planted_slip(self):
        output = self.check(FRAMES / "slide", status=1)
        expected = [f"SLIDE {side} {edge} near 2 px"
                    for side in ("right", "left") for edge in ("0->1", "1->2")]
        self.assertEqual(output.splitlines(), expected + ["FAIL slide (4 findings)"])

    def test_opposite_facing_frame(self):
        group = shutil.copytree(FRAMES / "steady", SCRATCH / "facing")
        shutil.copyfile(group / "right/3.png", group / "left/3.png")
        output = self.check(group, status=1)
        self.assertIn("FACING left", output)
        self.assertIn("MIRROR", output)

    def test_slip_only_on_wrap(self):
        group = SCRATCH / "wrap"
        # Rotate both cycles so the near foot stays planted from frame 5 to 0.
        for direction in DIRECTIONS:
            folder = group / direction
            folder.mkdir(parents=True)
            for slot in range(6):
                source = FRAMES / "steady" / direction / f"{(slot + 1) % 6}.png"
                shutil.copyfile(source, folder / f"{slot}.png")
        self.assertIn("PASS", self.check(group))

        # Move the planted sole on the final frame. Frame 4 uses the other foot.
        for direction, dx in (("right", 2), ("left", -2)):
            path = group / direction / "5.png"
            with Image.open(path) as source:
                frame = source.convert("RGBA")
            sole_row = frame.crop((0, 21, 24, 22))
            frame.paste((0, 0, 0, 0), (0, 21, 24, 22))
            frame.paste(sole_row, (dx, 21))
            frame.save(path)
        output = self.check(group, status=1)
        slides = [line for line in output.splitlines() if line.startswith("SLIDE")]
        self.assertCountEqual(slides, [f"SLIDE {d} 5->0 near 2 px" for d in DIRECTIONS])

    def test_missing_and_unreadable_frames(self):
        group = shutil.copytree(FRAMES / "steady", SCRATCH / "incomplete")
        frame = group / "right/3.png"
        frame.unlink()
        self.assertIn("INPUT", self.check(group, status=2))
        frame.write_bytes(b"fixture with invalid image data")
        self.assertIn("INPUT", self.check(group, status=2))

    def test_draw_invalid_parent(self):
        parent = SCRATCH / "ordinary file"
        parent.write_bytes(b"keep")
        output = self.command("draw-frames.py", parent / "frames", status=2)
        self.assertIn(parent.name, output)
        self.assertNotIn("Traceback", output)
        self.assertEqual(parent.read_bytes(), b"keep")

    def test_draw_failed_write_can_be_retried(self):
        folder = SCRATCH / "retry drawing"
        folder.mkdir()
        message = self.command("draw-frames.py", folder, status=2, preexec_fn=limit_output_file_size)
        self.assertNotIn("Traceback", message)
        self.assertEqual(list(folder.iterdir()), [])
        self.command("draw-frames.py", folder)
        self.assertEqual(len(list(folder.rglob("*.png"))), 36)

    def test_frame_regeneration(self):
        generated = SCRATCH / "redrawn"
        self.command("draw-frames.py", generated)
        paths = {
            Path(group, direction, f"{slot}.png")
            for group in ("steady", "reversed", "slide")
            for direction in DIRECTIONS
            for slot in range(6)
        }
        for source in (generated, FRAMES):
            self.assertEqual({p.relative_to(source) for p in source.rglob("*.png")}, paths)
        for path in sorted(paths):
            with Image.open(FRAMES / path) as original, Image.open(generated / path) as new:
                self.assertEqual((original.size, original.mode), ((24, 24), "RGBA"))
                self.assertEqual((new.size, new.mode), (original.size, original.mode))
                self.assertEqual(new.tobytes(), original.tobytes(), str(path))

    def test_runner_from_another_directory(self):
        entry = SCRATCH / "-entry with spaces"
        entry.mkdir()
        runner = entry / "run.sh"
        shutil.copy2(ROOT / "tests/run.sh", runner)
        # Exercise the entry point with just one real test to avoid recursion.
        (entry / "test_review.py").write_text(
            "import sys, unittest\n"
            f"sys.path.insert(0, {str(ROOT / 'tests')!r})\n"
            "from test_review import MotionReview\n"
            "unittest.main(defaultTest='MotionReview.test_steady_walk')\n",
            encoding="utf-8",
        )
        target = SCRATCH / "real temp"
        target.mkdir()
        alias = SCRATCH / "-temp link"
        alias.symlink_to(target, target_is_directory=True)
        run = subprocess.run(
            [runner.relative_to(SCRATCH)], cwd=SCRATCH, capture_output=True, text=True, timeout=30,
            env=dict(os.environ, PYTHON=sys.executable, TMPDIR=alias.name),
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("Ran 1 test", run.stderr)
        self.assertEqual(list(target.iterdir()), [])

    def test_sheet_reads_frame_pixels(self):
        copy = shutil.copytree(FRAMES, SCRATCH / "sheet-frames")
        normal, edited = (SCRATCH / name for name in ("normal.png", "edited.png"))
        marker = (237, 7, 147)
        self.command("contact-sheet.py", "sheet", copy, normal)
        with Image.open(normal) as sheet, Image.open(ROOT / "contact-sheet.png") as example:
            self.assertEqual(sheet.format, "PNG")
            self.assertEqual(sheet.size, example.size)
            example.verify()
            colors = sheet.convert("RGB").getcolors(sheet.width * sheet.height)
            self.assertFalse(any(color == marker for count, color in colors))

        # A new color in a single frame must appear once at 1x and nine times at 3x.
        path = copy / "steady/right/0.png"
        with Image.open(path) as source:
            frame = source.convert("RGBA")
        frame.putpixel((0, 0), (*marker, 255))
        frame.save(path)
        self.command("contact-sheet.py", "sheet", copy, edited)
        with Image.open(edited) as sheet:
            colors = sheet.convert("RGB").getcolors(sheet.width * sheet.height)
            self.assertIn((10, marker), colors)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(MotionReview)
    result = unittest.TestResult()
    suite.run(result)
    for case, detail in result.failures + result.errors:
        print(f"{case.id()}\n{detail}", file=sys.stderr)
    print(f"{'PASS' if result.wasSuccessful() else 'FAIL'}: {result.testsRun} tests, "
          f"{len(result.failures)} failures, {len(result.errors)} errors, {len(result.skipped)} skipped")
    sys.exit(0 if result.wasSuccessful() else 1)
