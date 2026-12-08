import unittest

from ReFreSH.MobileSuit.Core.SuitParser import SuitParser


class TestSuitParser(unittest.TestCase):

    def test_initialization(self):
        parser = SuitParser[int]("integer", int)
        self.assertEqual(parser.Name, "integer")
        self.assertIs(parser.Parser, int)

    def test_call(self):
        parser = SuitParser[int]("integer", int)
        self.assertEqual(parser("123"), 123)
        self.assertEqual(parser("-10"), -10)
        self.assertEqual(parser("0"), 0)

    def test_target_type(self):
        parser = SuitParser[int]("integer", int)
        self.assertIs(parser.TargetType, int)

    def test_from_converter(self):
        parser = SuitParser.FromConverter(
            int, lambda x: int(x) * 2, "double"
        )
        self.assertEqual(parser.Name, "double")
        self.assertIs(parser.TargetType, int)
        self.assertEqual(parser("5"), 10)

    def test_from_converter_default_name(self):
        parser = SuitParser.FromConverter(float, float)
        self.assertEqual(parser.Name, "")
        self.assertIs(parser.TargetType, float)
        self.assertEqual(parser("3.5"), 3.5)

    def test_from_name_with_parse(self):
        class CustomType:
            @staticmethod
            def Parse(value):
                return CustomType(value.upper())

            def __init__(self, value):
                self.value = value

        parser = SuitParser.FromName(CustomType, "custom")
        result = parser("hello")

        self.assertIsInstance(result, CustomType)
        self.assertEqual(result.value, "HELLO")
        self.assertIs(parser.TargetType, CustomType)

    def test_from_name_without_parse(self):
        parser = SuitParser.FromName(int, "integer")
        self.assertEqual(parser.Name, "integer")
        self.assertEqual(parser("42"), 42)
        self.assertIs(parser.TargetType, int)

    def test_invalid_input(self):
        parser = SuitParser.FromName(int, "integer")
        with self.assertRaises(ValueError):
            parser("invalid")

    def test_converter_returns_none(self):
        parser = SuitParser.FromConverter(
            int, lambda x: None
        )
        self.assertIsNone(parser(""))


if __name__ == "__main__":
    unittest.main()
