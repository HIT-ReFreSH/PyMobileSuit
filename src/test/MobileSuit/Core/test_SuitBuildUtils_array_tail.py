"""Regression tests for fixed arguments followed by a list argument."""

import asyncio
import unittest
from typing import List

from ReFreSH.DependencyInjection import ServiceBag
from ReFreSH.MobileSuit.Core.Services.ParsingService import (
    IParsingService,
    ParsingService,
)
from ReFreSH.MobileSuit.Core.SuitBuildUtils import GetArgs
from ReFreSH.MobileSuit.Core.SuitContext import SuitContext
from ReFreSH.MobileSuit.Core.SuitMethodShell import SuitMethodShell
from ReFreSH.MobileSuit.RequestStatus import RequestStatus


class TestArrayTailArguments(unittest.TestCase):
    def setUp(self):
        services = ServiceBag()
        services.AddSingletonInstance(IParsingService, ParsingService())
        self.context = SuitContext(services.Build())

    def test_list_only_consumes_all_tokens(self):
        def command(values: list[int]):
            pass

        self.assertEqual(GetArgs(command, ["1", "2"], self.context), [[1, 2]])

    def test_one_fixed_argument_is_preserved(self):
        def command(prefix: str, values: list[int]):
            pass

        self.assertEqual(
            GetArgs(command, ["sum", "1", "2"], self.context),
            ["sum", [1, 2]],
        )

    def test_two_fixed_arguments_are_preserved(self):
        def command(prefix: str, count: int, values: list[int]):
            pass

        self.assertEqual(
            GetArgs(command, ["sum", "2", "10", "20"], self.context),
            ["sum", 2, [10, 20]],
        )

    def test_empty_tail_preserves_fixed_argument(self):
        def command(prefix: str, values: list[int]):
            pass

        self.assertEqual(GetArgs(command, ["sum"], self.context), ["sum", []])

    def test_list_only_can_be_empty(self):
        def command(values: list[int]):
            pass

        self.assertEqual(GetArgs(command, [], self.context), [[]])

    def test_string_tail_does_not_repeat_prefix(self):
        def command(prefix: str, values: list[str]):
            pass

        self.assertEqual(
            GetArgs(command, ["say", "hello", "world"], self.context),
            ["say", ["hello", "world"]],
        )

    def test_typing_list_annotation_is_supported(self):
        def command(prefix: str, values: List[int]):
            pass

        self.assertEqual(
            GetArgs(command, ["sum", "3", "4"], self.context),
            ["sum", [3, 4]],
        )

    def test_invalid_tail_value_returns_none(self):
        def command(prefix: str, values: list[int]):
            pass

        self.assertIsNone(GetArgs(command, ["sum", "invalid"], self.context))

    def test_method_shell_executes_fixed_and_tail_arguments(self):
        def total(prefix: str, values: list[int]):
            return f"{prefix}: {sum(values)}"

        shell = SuitMethodShell.FromDelegate("total", total)
        self.context.Request = ["total", "sum", "2", "3"]

        asyncio.run(shell.Execute(self.context))

        self.assertEqual(self.context.RequestStatus, RequestStatus.Handled)
        self.assertEqual(self.context.Response, "sum: 5")


if __name__ == "__main__":
    unittest.main()
