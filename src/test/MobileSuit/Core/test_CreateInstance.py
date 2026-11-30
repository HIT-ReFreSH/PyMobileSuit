import unittest
from unittest.mock import create_autospec

from ReFreSH.CSharp import Linq
from ReFreSH.DependencyInjection import ServiceProvider
from ReFreSH.MobileSuit.Core.SuitBuildUtils import CreateInstance
from ReFreSH.MobileSuit.Core.SuitContext import SuitContext


class _NoArgApp(object):
    def __init__(self):
        self.created = True


class _DependentApp(object):
    def __init__(self, ctx: SuitContext):
        self.ctx = ctx


class TestFirstOrDefault(unittest.TestCase):
    """Regression tests: FirstOrDefault must work on built-in iterables."""

    def test_returns_first_match(self):
        self.assertEqual(Linq.FirstOrDefault([1, 2, 3, 4], lambda x: x > 2), 3)

    def test_returns_none_when_no_match(self):
        self.assertIsNone(Linq.FirstOrDefault([1, 2, 3], lambda x: x > 10))

    def test_without_predicate_returns_first_element(self):
        self.assertEqual(Linq.FirstOrDefault(["a", "b"]), "a")

    def test_without_predicate_on_empty_returns_none(self):
        # Previously raised StopIteration instead of returning the default.
        self.assertIsNone(Linq.FirstOrDefault([]))

    def test_works_on_generators(self):
        self.assertEqual(Linq.FirstOrDefault(x * x for x in range(5) if x > 2), 9)


class TestCreateInstance(unittest.TestCase):
    """Regression tests: CreateInstance crashed with
    "'list' object has no attribute 'FirstOrDefault'", so no command could run."""

    def setUp(self):
        self.sp = create_autospec(ServiceProvider)
        self.sp.GetService.return_value = None
        self.context = SuitContext(self.sp)

    def test_creates_instance_with_no_arg_constructor(self):
        instance = CreateInstance(_NoArgApp, self.context)
        self.assertIsInstance(instance, _NoArgApp)
        self.assertTrue(instance.created)

    def test_injects_suit_context_into_constructor(self):
        instance = CreateInstance(_DependentApp, self.context)
        self.assertIsInstance(instance, _DependentApp)
        self.assertIs(instance.ctx, self.context)

    def test_returns_registered_service_without_constructing(self):
        existing = _NoArgApp()
        self.sp.GetService.return_value = existing
        self.assertIs(CreateInstance(_NoArgApp, self.context), existing)


if __name__ == '__main__':
    unittest.main()
