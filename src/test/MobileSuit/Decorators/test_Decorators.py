import sys
import unittest
from pathlib import Path

# Add the project's src directory to Python's import path.
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ReFreSH.MobileSuit.Decorators import (
    DecoratorNames,
    SuitAlias,
    SuitArgInjected,
    SuitIgnore,
    SuitInfo,
)


class TestDecorators(unittest.TestCase):

    def test_suit_ignore_marks_function(self):
        def sample_function():
            return "ok"

        decorated = SuitIgnore(sample_function)

        self.assertIs(decorated, sample_function)
        self.assertTrue(
            getattr(sample_function, DecoratorNames.suit_ignored)
        )

    def test_suit_alias_adds_alias(self):
        def sample_function():
            pass

        decorated = SuitAlias("start")(sample_function)

        self.assertIs(decorated, sample_function)
        self.assertEqual(
            getattr(sample_function, DecoratorNames.suit_alias),
            ["start"],
        )

    def test_suit_alias_supports_multiple_aliases(self):
        def sample_function():
            pass

        SuitAlias("start")(sample_function)
        SuitAlias("run")(sample_function)

        self.assertEqual(
            getattr(sample_function, DecoratorNames.suit_alias),
            ["start", "run"],
        )

    def test_suit_info_uses_none_as_default_resource(self):
        def sample_function():
            pass

        decorated = SuitInfo("Shows help information")(sample_function)

        self.assertIs(decorated, sample_function)
        self.assertEqual(
            getattr(sample_function, DecoratorNames.suit_info),
            ("Shows help information", None),
        )

    def test_suit_info_stores_resource_object(self):
        class Resource:
            pass

        def sample_function():
            pass

        SuitInfo("Localized information", Resource)(sample_function)

        self.assertEqual(
            getattr(sample_function, DecoratorNames.suit_info),
            ("Localized information", Resource),
        )

    def test_suit_arg_injected_adds_argument_name(self):
        def sample_function(context):
            return context

        decorated = SuitArgInjected("context")(sample_function)

        self.assertIs(decorated, sample_function)
        self.assertEqual(
            getattr(sample_function, DecoratorNames.suit_injected),
            ["context"],
        )

    def test_suit_arg_injected_supports_multiple_arguments(self):
        def sample_function(context, service):
            pass

        SuitArgInjected("context")(sample_function)
        SuitArgInjected("service")(sample_function)

        self.assertEqual(
            getattr(sample_function, DecoratorNames.suit_injected),
            ["context", "service"],
        )

    def test_decorators_can_be_combined(self):
        def sample_function():
            return "combined"

        decorated = SuitAlias("launch")(
            SuitInfo("Launch command")(SuitIgnore(sample_function))
        )

        self.assertIs(decorated, sample_function)
        self.assertTrue(
            getattr(sample_function, DecoratorNames.suit_ignored)
        )
        self.assertEqual(
            getattr(sample_function, DecoratorNames.suit_alias),
            ["launch"],
        )
        self.assertEqual(
            getattr(sample_function, DecoratorNames.suit_info),
            ("Launch command", None),
        )


if __name__ == "__main__":
    unittest.main()