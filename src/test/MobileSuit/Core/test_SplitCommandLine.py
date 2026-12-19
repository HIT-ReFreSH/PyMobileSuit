import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import unittest

from ReFreSH.MobileSuit.Core.Middlewares.UserInputMiddleware import SplitCommandLine, UnescapeArgument


class TestSplitCommandLine(unittest.TestCase):
    """Tests of the command line tokenizer used by UserInputMiddleware."""

    def test_plain_words(self):
        for raw, expected in [
            ('say hello', ['say', 'hello']),
            ('  say   hello  ', ['say', 'hello']),
            ('echo 完成 done', ['echo', '完成', 'done']),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(SplitCommandLine(raw), (expected, []))

    def test_quoted_words_keep_spaces(self):
        for raw, expected in [
            ('say "hello world"', ['say', 'hello world']),
            ("say 'hello world'", ['say', 'hello world']),
            ('echo "中文 带空格" 尾巴', ['echo', '中文 带空格', '尾巴']),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(SplitCommandLine(raw), (expected, []))

    def test_non_ascii_arguments_are_not_mangled(self):
        """Arguments with CJK, Cyrillic or accented letters must survive as is."""

        for raw, expected in [
            ('echo 中文测试', ['echo', '中文测试']),
            ('echo привет', ['echo', 'привет']),
            ('x 序号 42', ['x', '序号', '42']),
            ('say café', ['say', 'café']),
            ('say "привет мир"', ['say', 'привет мир']),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(SplitCommandLine(raw), (expected, []))

    def test_escape_sequences_are_still_decoded(self):
        for raw, expected in [
            ('x a\\nb', ['x', 'a\nb']),
            ('x a\\tb', ['x', 'a\tb']),
            ('x "a\\"b"', ['x', 'a"b']),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(SplitCommandLine(raw), (expected, []))

    def test_last_argument_is_not_dropped(self):
        """Unterminated quotes and trailing backslashes must keep the text."""

        for raw, expected in [
            ('echo "abc', ['echo', 'abc']),
            ("echo 'abc", ['echo', 'abc']),
            ('echo abc\\', ['echo', 'abc\\']),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(SplitCommandLine(raw), (expected, []))

    def test_io_redirection(self):
        self.assertEqual(SplitCommandLine('task > out.txt'), (['task'], ['>', 'out.txt']))
        self.assertEqual(SplitCommandLine('cat < in.txt'), (['cat'], ['<', 'in.txt']))

    def test_comment_is_ignored(self):
        """`#` starts a comment; the rest of the line must be dropped, not crash."""

        for raw, expected in [
            ('echo hi # note', ['echo', 'hi']),
            ('echo hi#note', ['echo', 'hi']),
            ('# only a comment', []),
            ('echo "a # b"', ['echo', 'a # b']),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(SplitCommandLine(raw), (expected, []))

    def test_empty_line(self):
        self.assertEqual(SplitCommandLine(''), ([], []))
        self.assertEqual(SplitCommandLine('   '), ([], []))


class TestUnescapeArgument(unittest.TestCase):
    """Tests of the per-argument unescaper."""

    def test_non_ascii_round_trip(self):
        for raw in ['中文测试', 'привет', 'café', '序号-42', 'emoji😀']:
            with self.subTest(raw=raw):
                self.assertEqual(UnescapeArgument(raw), raw)

    def test_known_escapes(self):
        self.assertEqual(UnescapeArgument('a\\nb'), 'a\nb')
        self.assertEqual(UnescapeArgument('a\\\\b'), 'a\\b')

    def test_dangling_backslash_is_kept(self):
        self.assertEqual(UnescapeArgument('C:\\dir\\'), 'C:\\dir\\')


if __name__ == '__main__':
    unittest.main()
