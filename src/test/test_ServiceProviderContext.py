import unittest

from ReFreSH.DependencyInjection import ServiceBag


class TestServiceProviderContext(unittest.TestCase):
    def test_root_context_binds_provider_and_resolves_service(self):
        bag = ServiceBag()
        service = object()
        bag.AddSingletonInstance(object, service)
        provider = bag.Build()

        with provider as context:
            self.assertIs(context, provider)
            self.assertIs(context.GetRequiredService(object), service)

    def test_scoped_context_binds_scope_and_resolves_service(self):
        bag = ServiceBag()
        bag.AddScoped(object, factory=lambda: object(), dependencies=[])
        provider = bag.Build()
        scope = provider.CreateScope()

        with scope as context:
            self.assertIs(context, scope)
            service = context.GetRequiredService(object)
            self.assertIs(context.GetRequiredService(object), service)

    def test_context_does_not_suppress_body_exceptions(self):
        provider = ServiceBag().Build()
        error = ValueError('body failed')

        with self.assertRaises(ValueError) as raised:
            with provider:
                raise error
        self.assertIs(raised.exception, error)


if __name__ == '__main__':
    unittest.main()
