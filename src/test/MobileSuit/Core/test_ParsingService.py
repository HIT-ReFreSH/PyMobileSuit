import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import unittest
from unittest.mock import Mock

from ReFreSH.MobileSuit.Core.Services.ParsingService import ParsingService, ParseBool
from ReFreSH.MobileSuit.Core.SuitBuildUtils import CreateConverterFactory, GetArgs
from ReFreSH.MobileSuit.Core.SuitContext import SuitContext


class TestParseBool(unittest.TestCase):
    """Tests of ParseBool itself."""

    def test_true_values(self):
        for raw in ['true', 'True', 'TRUE', '1', 'yes', 'y', 'on', '  true  ']:
            self.assertIs(ParseBool(raw), True, f'{raw!r} should be True')

    def test_false_values(self):
        for raw in ['false', 'False', 'FALSE', '0', 'no', 'n', 'off', '  false  ']:
            self.assertIs(ParseBool(raw), False, f'{raw!r} should be False')

    def test_invalid_values_raise_value_error(self):
        for raw in ['', ' ', 'maybe', '2', 'truthy', 'falsy']:
            with self.assertRaises(ValueError, msg=f'{raw!r} should be rejected'):
                ParseBool(raw)


class TestParsingServiceBool(unittest.TestCase):
    """Tests of the bool parser registered in ParsingService."""

    def setUp(self):
        self.service = ParsingService()
        self.converter = self.service.Get(bool)

    def test_bool_parser_returns_true(self):
        for raw in ['true', 'True', '1', 'yes', 'on']:
            self.assertIs(self.converter(raw), True, raw)

    def test_bool_parser_returns_false(self):
        # This is the regression of the reported issue: bool("false") is True.
        for raw in ['false', 'False', '0', 'no', 'off']:
            self.assertIs(self.converter(raw), False, raw)

    def test_bool_parser_rejects_invalid_literal(self):
        with self.assertRaises(ValueError):
            self.converter('maybe')

    def test_other_parsers_are_not_affected(self):
        self.assertEqual(self.service.Get(int)('42'), 42)
        self.assertAlmostEqual(self.service.Get(float)('1.5'), 1.5)

    def test_add_parser_overwrites_the_parser_with_the_same_name(self):
        self.service.Add(bool, lambda s: True, 'always-true')
        self.service.Add(bool, lambda s: False, 'always-true')
        self.assertIs(self.service.Get(bool, 'always-true')('anything'), False)

    def test_get_falls_back_to_json_for_unregistered_type(self):
        self.assertEqual(self.service.Get(list)('["a", "b"]'), ['a', 'b'])


class TestBoolArgumentBinding(unittest.TestCase):
    """Tests that a bool parameter of a command is parsed correctly."""

    def setUp(self):
        self.service = ParsingService()
        self.context = Mock(spec=SuitContext)
        self.context.GetRequiredService.return_value = self.service
        self.context.GetService.return_value = None

    def test_converter_factory_uses_the_bool_parser(self):
        convert = CreateConverterFactory(bool, None)(self.context)
        self.assertIs(convert('false'), False)
        self.assertIs(convert('true'), True)

    def test_get_args_parses_bool_parameter(self):
        def set_flag(flag: bool):
            return flag

        self.assertEqual(GetArgs(set_flag, ['false'], self.context), [False])
        self.assertEqual(GetArgs(set_flag, ['0'], self.context), [False])
        self.assertEqual(GetArgs(set_flag, ['true'], self.context), [True])

    def test_get_args_rejects_invalid_bool_parameter(self):
        def set_flag(flag: bool):
            return flag

        self.assertIsNone(GetArgs(set_flag, ['maybe'], self.context))


if __name__ == '__main__':
    unittest.main()
