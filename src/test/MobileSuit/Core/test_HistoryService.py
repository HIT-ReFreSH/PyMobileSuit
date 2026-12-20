import unittest

from ReFreSH.MobileSuit.Core.Services.HistoryService import HistoryService, IHistoryService
from ReFreSH.MobileSuit.RequestStatus import RequestStatus


class TestHistoryService(unittest.TestCase):
    def setUp(self):
        self.history = HistoryService()

    def test_default_values(self):
        """A new HistoryService starts with Ok status and no response."""
        self.assertEqual(self.history.Status, RequestStatus.Ok)
        self.assertIsNone(self.history.Response)

    def test_set_status(self):
        """Every RequestStatus value can be stored and read back."""
        for status in RequestStatus:
            with self.subTest(status=status):
                self.history.Status = status
                self.assertEqual(self.history.Status, status)

    def test_set_response(self):
        """Response keeps the last string assigned, including an empty one."""
        for response in ["hello", "", "多语言 response"]:
            with self.subTest(response=response):
                self.history.Response = response
                self.assertEqual(self.history.Response, response)

    def test_reset_response_to_none(self):
        """Response can be cleared back to None."""
        self.history.Response = "something"
        self.history.Response = None
        self.assertIsNone(self.history.Response)

    def test_status_and_response_are_independent(self):
        """Changing one property does not change the other."""
        self.history.Status = RequestStatus.Faulted
        self.history.Response = "error"
        self.history.Status = RequestStatus.Handled
        self.assertEqual(self.history.Response, "error")
        self.history.Response = "done"
        self.assertEqual(self.history.Status, RequestStatus.Handled)

    def test_instances_do_not_share_state(self):
        """Two HistoryService objects keep separate values."""
        other = HistoryService()
        self.history.Status = RequestStatus.Running
        self.history.Response = "first"
        self.assertEqual(other.Status, RequestStatus.Ok)
        self.assertIsNone(other.Response)

    def test_interface_cannot_be_instantiated(self):
        """IHistoryService is abstract and cannot be created directly."""
        with self.assertRaises(TypeError):
            IHistoryService()

    def test_is_instance_of_interface(self):
        self.assertIsInstance(self.history, IHistoryService)


if __name__ == '__main__':
    unittest.main()
