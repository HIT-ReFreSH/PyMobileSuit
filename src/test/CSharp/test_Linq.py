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

    def test_linq_first_or_default_no_predicate(self):
        """Test FirstOrDefault returns the first element when no predicate is given."""
        self.assertEqual(FirstOrDefault([7, 8, 9]), 7)

    def test_linq_first_or_default_empty_no_predicate(self):
        """Test FirstOrDefault returns None (not StopIteration) for an empty sequence without predicate."""
        self.assertIsNone(FirstOrDefault([]))

    def test_linq_first_or_default_empty_with_predicate(self):
        """Test FirstOrDefault returns None for an empty sequence with a predicate."""
        self.assertIsNone(FirstOrDefault([], lambda x: True))

    def test_linq_first_or_default_custom_default(self):
        """Test FirstOrDefault returns the given default value when nothing matches."""
        self.assertEqual(FirstOrDefault([], default=-1), -1)
        self.assertEqual(FirstOrDefault([1, 2, 3], lambda x: x > 5, -1), -1)

    def test_linq_first_or_default_generator(self):
        """Test FirstOrDefault works on generators and other non-list iterables."""
        self.assertEqual(FirstOrDefault(x * x for x in range(5)), 0)
        self.assertEqual(FirstOrDefault((x for x in range(10)), lambda x: x % 4 == 3), 3)
        self.assertIsNone(FirstOrDefault(x for x in range(0)))

    def test_linq_first_or_default_falsy_element(self):
        """Test FirstOrDefault returns falsy elements (0, '', False) correctly instead of the default."""
        self.assertEqual(FirstOrDefault([0, 1], default=-1), 0)
        self.assertEqual(FirstOrDefault(['', 'a'], lambda s: len(s) == 0, 'x'), '')


if __name__ == '__main__':
    unittest.main()
