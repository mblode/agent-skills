from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


EXTRACT = Path(__file__).resolve().parents[2] / 'skills/ui-animation/scripts/extract_frames.py'


@unittest.skipUnless(shutil.which('ffmpeg'), 'frame extraction requires ffmpeg')
class ExtractFrames(unittest.TestCase):
    def test_shorter_window_cannot_replace_previous_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'clip.y4m'
            source.write_bytes(
                b'YUV4MPEG2 W16 H16 F30:1 Ip Cmono\n'
                + b''.join(b'FRAME\n' + bytes([i]) * 256 for i in range(42))
            )
            opening = root / 'open'
            closing = root / 'close'
            command = [sys.executable, EXTRACT, source]
            subprocess.run([*command, opening, '--duration', '1'], check=True, capture_output=True)
            self.assertEqual(len(list(opening.glob('frame_*.png'))), 30)
            original = {p.name: p.read_bytes() for p in opening.iterdir()}

            retry = subprocess.run([*command, opening, '--start', '1'], capture_output=True, text=True)
            self.assertNotEqual(retry.returncode, 0)
            self.assertIn('new directory', retry.stderr)
            self.assertEqual({p.name: p.read_bytes() for p in opening.iterdir()}, original)

            subprocess.run([*command, closing, '--start', '1'], check=True, capture_output=True)
            self.assertEqual(len(list(closing.glob('frame_*.png'))), 12)
            self.assertTrue((closing / 'contact_sheet.png').is_file())
