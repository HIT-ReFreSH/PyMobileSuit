import unittest
from inspect import signature
from typing import List

from ReFreSH.MobileSuit.Core.SuitBuildUtils import CreateConverterFactory, GetArg, GetArrayArg
from ReFreSH.MobileSuit.Decorators import SuitAlias, SuitArgParser
from ReFreSH.MobileSuit.Decorators.DecoratorUtils import get_alias, get_parser
from ReFreSH.MobileSuit.Decorators.SuitArgParser import SuitArgParserInfo


class HexConverter:
    """A converter class used by the tests below."""

    @staticmethod
    def hex(s: str) -> int:
        return int(s, 16)

    @staticmethod
    def binint(s: str) -> int:
        return int(s, 2)


class Point:
    def __init__(self, s: str):
        x, y = s.split(',')
        self.x, self.y = int(x), int(y)


class TestSuitArgParserDecorator(unittest.TestCase):
    """@SuitArgParser should store the parser info where get_parser() reads it."""

    def test_get_parser_finds_decorated_parser(self):
        @SuitArgParser('n', 'hex', int, HexConverter)
        def command(n: int):
            pass

        info = get_parser(command, 'n')
        self.assertIsInstance(info, SuitArgParserInfo)
        self.assertEqual(info.Name, 'hex')
        self.assertEqual(info.Converter('ff'), 255)

    def test_get_parser_returns_none_for_other_arguments(self):
        @SuitArgParser('n', 'hex', int, HexConverter)
        def command(n: int, m: int):
            pass

        self.assertIsNone(get_parser(command, 'm'))

    def test_multiple_arguments(self):
        @SuitArgParser('a', 'hex', int, HexConverter)
        @SuitArgParser('b', 'bin', int, HexConverter)
        def command(a: int, b: int):
            pass

        self.assertEqual(get_parser(command, 'a').Converter('10'), 16)
        self.assertEqual(get_parser(command, 'b').Converter('10'), 2)

    def test_does_not_overwrite_alias_storage(self):
        """Regression: @SuitArgParser used to write into the alias attribute."""

        @SuitArgParser('n', 'hex', int, HexConverter)
        def command(n: int):
            pass

        self.assertEqual(get_alias(command), [])

    def test_can_be_combined_with_suit_alias(self):
        """Regression: @SuitAlias on top of @SuitArgParser raised AttributeError."""

        @SuitAlias('c')
        @SuitArgParser('n', 'hex', int, HexConverter)
        def command(n: int):
            pass

        self.assertEqual(get_alias(command), ['c'])
        self.assertEqual(get_parser(command, 'n').Converter('a'), 10)


class TestSuitArgParserInfo(unittest.TestCase):
    """Tests for SuitArgParserInfo.FromDecorator."""

    def test_without_target_has_no_converter(self):
        info = SuitArgParserInfo.FromDecorator('name')
        self.assertEqual(info.Name, 'name')
        self.assertIsNone(info.Converter)

    def test_method_named_like_parser(self):
        info = SuitArgParserInfo.FromDecorator('hex', int, HexConverter)
        self.assertEqual(info.Converter('1f'), 31)

    def test_method_named_parser_plus_type(self):
        # 'bin' + nameof(int) == 'binint'
        info = SuitArgParserInfo.FromDecorator('bin', int, HexConverter)
        self.assertEqual(info.Converter('101'), 5)

    def test_falls_back_to_target_constructor(self):
        info = SuitArgParserInfo.FromDecorator('', Point)
        point = info.Converter('3,4')
        self.assertEqual((point.x, point.y), (3, 4))


class TestConverterWithCustomParser(unittest.TestCase):
    """CreateConverterFactory / GetArg must use the custom converter."""

    def test_create_converter_factory_returns_callable_converter(self):
        """Regression: the factory used to return the SuitArgParserInfo object itself."""
        info = SuitArgParserInfo('hex', HexConverter.hex)
        convert = CreateConverterFactory(int, info)(None)
        self.assertTrue(callable(convert))
        self.assertEqual(convert('ff'), 255)

    def test_str_without_custom_parser_is_returned_as_is(self):
        convert = CreateConverterFactory(str, None)(None)
        self.assertEqual(convert('hello'), 'hello')

    def test_get_arg_uses_decorated_parser(self):
        @SuitArgParser('n', 'hex', int, HexConverter)
        def command(n: int):
            pass

        parameter = signature(command).parameters['n']
        value, step = GetArg(parameter, command, 'ff', None)
        self.assertEqual(value, 255)
        self.assertEqual(step, 1)

    def test_get_array_arg_uses_decorated_parser(self):
        @SuitArgParser('numbers', 'hex', int, HexConverter)
        def command(numbers: List[int]):
            pass

        parameter = signature(command).parameters['numbers']
        values, count = GetArrayArg(parameter, command, ['a', 'b', '10'], None)
        self.assertEqual(values, [10, 11, 16])
        self.assertEqual(count, 3)


if __name__ == '__main__':
    unittest.main()
