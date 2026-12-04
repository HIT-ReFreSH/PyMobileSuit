import unittest

from ReFreSH.CSharp.Linq import FirstOrDefault


class TestReFreSH(unittest.TestCase):


    def test_linq_first_or_default_found(self):
        """Test linq_first_or_default returns the first matching element."""
        l = [1, 2, 3, 4, 5]
        f = lambda x: x > 3
        result = FirstOrDefault(l, f)
        self.assertEqual(result, 4)

    def test_linq_first_or_default_not_found(self):
        """Test linq_first_or_default returns None when no matching element is found."""
        l = [1, 2, 3]
        f = lambda x: x > 5
        result = FirstOrDefault(l, f)
        self.assertIsNone(result)


    def test_linq_first_or_default_empty_without_predicate(self):
        """Empty iterables return None without requiring a predicate."""
        for values in ([], (), iter([])):
            with self.subTest(iterable_type=type(values).__name__):
                self.assertIsNone(FirstOrDefault(values))

    def test_linq_first_or_default_exhausted_iterator(self):
        """An already consumed iterator has no first element."""
        values = iter([1])
        next(values)
        self.assertIsNone(FirstOrDefault(values))

    def test_linq_first_or_default_preserves_first_value(self):
        """Falsy first elements must not be skipped."""
        for first in (0, False, "", None, 3):
            with self.subTest(first=first):
                self.assertIs(FirstOrDefault([first, 99]), first)

    def test_linq_first_or_default_consumes_only_first_item(self):
        """Unfiltered lookup leaves the rest of a generator available."""
        values = (value for value in [1, 2, 3])
        self.assertEqual(FirstOrDefault(values), 1)
        self.assertEqual(list(values), [2, 3])


if __name__ == '__main__':
    unittest.main()
