"""Reject a different or modified metric reference before importing it."""
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.analise import conferir_trackeval as checker


class ReferenceTests(unittest.TestCase):
    def test_rejects_different_commit(self):
        with patch.object(checker.subprocess, 'check_output', return_value='different\n'):
            with self.assertRaisesRegex(ValueError, 'commit'):
                checker.require_reference(Path('reference'))

    def test_rejects_dirty_tree(self):
        with patch.object(checker.subprocess, 'check_output',
                          side_effect=['12c8791b303e0a0b50f753af204249e622d0281a\n', ' M trackeval/metrics/hota.py\n']):
            with self.assertRaisesRegex(ValueError, 'modified'):
                checker.require_reference(Path('reference'))

    def test_accepts_clean_pinned_tree(self):
        commit = '12c8791b303e0a0b50f753af204249e622d0281a'
        with patch.object(checker.subprocess, 'check_output', side_effect=[commit + '\n', '']):
            self.assertEqual(checker.require_reference(Path('reference')), commit)


if __name__ == '__main__':
    unittest.main()
