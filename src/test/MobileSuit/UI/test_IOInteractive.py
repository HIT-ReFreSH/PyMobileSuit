import io
import unittest
from unittest.mock import patch

from ReFreSH.MobileSuit.UI.IOInteractive import IOInteractive, InteractiveStyle, Key, ReadKey, _DecodeSingleChar, _IsTerminal


def make(keys=None, lines="", interactive=True):
    """Create an IOInteractive that reads scripted keys/lines and writes into a StringIO."""
    key_iter = iter(keys or [])
    out = io.StringIO()
    ui = IOInteractive(keyReader=lambda: next(key_iter), output=out,
                       input=io.StringIO(lines), interactive=interactive)
    return ui, out


class TestParseRange(unittest.TestCase):
    def test_example_from_issue(self):
        self.assertEqual(IOInteractive.ParseRange("1-3 5 7-9"), [1, 2, 3, 5, 7, 8, 9])

    def test_single_number(self):
        self.assertEqual(IOInteractive.ParseRange("4"), [4])

    def test_empty_and_none(self):
        self.assertEqual(IOInteractive.ParseRange(""), [])
        self.assertEqual(IOInteractive.ParseRange(None), [])

    def test_extra_spaces_and_commas(self):
        self.assertEqual(IOInteractive.ParseRange("  1-2,4   6 "), [1, 2, 4, 6])

    def test_duplicates_removed_order_kept(self):
        self.assertEqual(IOInteractive.ParseRange("3 1-3"), [3, 1, 2])

    def test_same_start_and_end(self):
        self.assertEqual(IOInteractive.ParseRange("2-2"), [2])

    def test_reversed_range_raises(self):
        with self.assertRaises(ValueError):
            IOInteractive.ParseRange("5-3")

    def test_not_a_number_raises(self):
        with self.assertRaises(ValueError):
            IOInteractive.ParseRange("a-3")

    def test_too_many_hyphens_raises(self):
        with self.assertRaises(ValueError):
            IOInteractive.ParseRange("1-2-3")


class TestSingleSelection(unittest.TestCase):
    def test_enter_selects_first_by_default(self):
        ui, _ = make([Key.ENTER])
        self.assertEqual(ui.SingleSelection(["a", "b", "c"]), "a")

    def test_down_moves_selection(self):
        ui, _ = make([Key.DOWN, Key.DOWN, Key.ENTER])
        self.assertEqual(ui.SingleSelection(["a", "b", "c"]), "c")

    def test_up_wraps_to_last(self):
        ui, _ = make([Key.UP, Key.ENTER])
        self.assertEqual(ui.SingleSelection(["a", "b", "c"]), "c")

    def test_down_wraps_to_first(self):
        ui, _ = make([Key.DOWN, Key.DOWN, Key.DOWN, Key.ENTER])
        self.assertEqual(ui.SingleSelection(["a", "b", "c"]), "a")

    def test_other_keys_are_ignored(self):
        ui, _ = make([Key.OTHER, Key.SPACE, Key.DOWN, Key.ENTER])
        self.assertEqual(ui.SingleSelection(["a", "b"]), "b")

    def test_single_item(self):
        ui, _ = make([Key.DOWN, Key.ENTER])
        self.assertEqual(ui.SingleSelection(["only"]), "only")

    def test_empty_list_returns_none(self):
        ui, _ = make([])
        self.assertIsNone(ui.SingleSelection([]))

    def test_ctrl_c_cancels(self):
        ui, _ = make([Key.DOWN, Key.CTRL_C])
        self.assertIsNone(ui.SingleSelection(["a", "b"]))

    def test_esc_cancels(self):
        ui, _ = make([Key.ESC])
        self.assertIsNone(ui.SingleSelection(["a", "b"]))

    def test_keyboard_interrupt_cancels(self):
        def raise_interrupt():
            raise KeyboardInterrupt
        ui = IOInteractive(keyReader=raise_interrupt, output=io.StringIO(), interactive=True)
        self.assertIsNone(ui.SingleSelection(["a", "b"]))

    def test_serializer_and_prompt_are_rendered(self):
        ui, out = make([Key.ENTER])
        ui.SingleSelection([1, 2], prompt="Pick one", serializer=lambda x: f"item-{x}")
        text = out.getvalue()
        self.assertIn("Pick one", text)
        self.assertIn("item-1", text)
        self.assertIn("item-2", text)

    def test_cursor_is_restored(self):
        ui, out = make([Key.CTRL_C])
        ui.SingleSelection(["a"])
        self.assertTrue(out.getvalue().endswith("\x1b[?25h"))


class TestMultiSelection(unittest.TestCase):
    def test_space_toggles_and_enter_confirms(self):
        ui, _ = make([Key.SPACE, Key.DOWN, Key.DOWN, Key.SPACE, Key.ENTER])
        self.assertEqual(ui.MultiSelection(["a", "b", "c"]), ["a", "c"])

    def test_toggle_twice_unselects(self):
        ui, _ = make([Key.SPACE, Key.SPACE, Key.ENTER])
        self.assertEqual(ui.MultiSelection(["a", "b"]), [])

    def test_result_keeps_original_order(self):
        ui, _ = make([Key.UP, Key.SPACE, Key.UP, Key.UP, Key.SPACE, Key.ENTER])
        self.assertEqual(ui.MultiSelection(["a", "b", "c"]), ["a", "c"])

    def test_nothing_selected_returns_empty_list(self):
        ui, _ = make([Key.ENTER])
        self.assertEqual(ui.MultiSelection(["a", "b"]), [])

    def test_empty_list_returns_empty_list(self):
        ui, _ = make([])
        self.assertEqual(ui.MultiSelection([]), [])

    def test_ctrl_c_cancels(self):
        ui, _ = make([Key.SPACE, Key.CTRL_C])
        self.assertIsNone(ui.MultiSelection(["a", "b"]))

    def test_checked_marker_is_rendered(self):
        ui, out = make([Key.SPACE, Key.ENTER])
        ui.MultiSelection(["a", "b"])
        self.assertIn("[x]", out.getvalue())
        self.assertIn("[ ]", out.getvalue())


class TestConfirm(unittest.TestCase):
    def test_enter_returns_yes_by_default(self):
        ui, _ = make([Key.ENTER])
        self.assertTrue(ui.Confirm("Continue?"))

    def test_default_false(self):
        ui, _ = make([Key.ENTER])
        self.assertFalse(ui.Confirm("Continue?", default_value=False))

    def test_arrow_switches(self):
        ui, _ = make([Key.RIGHT, Key.ENTER])
        self.assertFalse(ui.Confirm("Continue?", default_value=True))

    def test_y_and_n_keys(self):
        ui, _ = make([Key.YES])
        self.assertTrue(ui.Confirm("Continue?", default_value=False))
        ui, _ = make([Key.NO])
        self.assertFalse(ui.Confirm("Continue?", default_value=True))

    def test_ctrl_c_cancels(self):
        ui, _ = make([Key.CTRL_C])
        self.assertIsNone(ui.Confirm("Continue?"))


class TestLineBasedFallback(unittest.TestCase):
    def test_single_selection_by_number(self):
        ui, _ = make(lines="5\nx\n2\n", interactive=False)
        self.assertEqual(ui.SingleSelection(["a", "b", "c"]), "b")

    def test_single_selection_eof(self):
        ui, _ = make(lines="", interactive=False)
        self.assertIsNone(ui.SingleSelection(["a"]))

    def test_multi_selection_by_range(self):
        ui, _ = make(lines="9\n1-x\n3 1-2\n", interactive=False)
        self.assertEqual(ui.MultiSelection(["a", "b", "c"]), ["a", "b", "c"])

    def test_multi_selection_eof(self):
        ui, _ = make(lines="", interactive=False)
        self.assertIsNone(ui.MultiSelection(["a"]))

    def test_confirm_by_line(self):
        ui, _ = make(lines="maybe\nyes\n", interactive=False)
        self.assertTrue(ui.Confirm("OK?"))
        ui, _ = make(lines="N\n", interactive=False)
        self.assertFalse(ui.Confirm("OK?"))

    def test_confirm_empty_line_uses_default(self):
        ui, _ = make(lines="\n", interactive=False)
        self.assertFalse(ui.Confirm("OK?", default_value=False))

    def test_confirm_eof(self):
        ui, _ = make(lines="", interactive=False)
        self.assertIsNone(ui.Confirm("OK?"))


class InterruptingInput(io.StringIO):
    """Input stream that behaves like a user pressing Ctrl+C while a line is being read."""

    def readline(self, *args):
        raise KeyboardInterrupt


class TestLineBasedCancellation(unittest.TestCase):
    """Regression tests: Ctrl+C in line-based mode must return None instead of crashing."""

    def make(self):
        return IOInteractive(output=io.StringIO(), input=InterruptingInput(), interactive=False)

    def test_single_selection_ctrl_c_returns_none(self):
        self.assertIsNone(self.make().SingleSelection(["a", "b"]))

    def test_multi_selection_ctrl_c_returns_none(self):
        self.assertIsNone(self.make().MultiSelection(["a", "b"]))

    def test_confirm_ctrl_c_returns_none(self):
        self.assertIsNone(self.make().Confirm("OK?", default_value=True))


class TestDefaultKeyReaderUsesInputStream(unittest.TestCase):
    """Regression tests: without a custom keyReader, keys are read from the given input stream."""

    def make(self, keys):
        return IOInteractive(output=io.StringIO(), input=io.StringIO(keys), interactive=True)

    def test_single_selection_reads_arrow_keys_from_input(self):
        self.assertEqual(self.make("\x1b[B\x1b[B\r").SingleSelection(["a", "b", "c"]), "c")

    def test_multi_selection_reads_space_from_input(self):
        self.assertEqual(self.make(" \x1b[B\x1b[B \r").MultiSelection(["a", "b", "c"]), ["a", "c"])

    def test_confirm_reads_arrow_keys_from_input(self):
        self.assertFalse(self.make("\x1b[C\r").Confirm("OK?", default_value=True))

    def test_ctrl_c_character_from_input_cancels(self):
        self.assertIsNone(self.make("\x03").SingleSelection(["a", "b"]))

    def test_end_of_input_cancels_instead_of_looping(self):
        self.assertIsNone(self.make("\x1b[B").SingleSelection(["a", "b"]))
        self.assertIsNone(self.make("").MultiSelection(["a", "b"]))
        self.assertIsNone(self.make("\x1b").Confirm("OK?"))

    def test_unknown_escape_sequence_is_treated_as_esc(self):
        self.assertIsNone(self.make("\x1b[Z").SingleSelection(["a", "b"]))

    def test_hub_input_is_used_by_default_key_reader(self):
        class FakeHub:
            Output = io.StringIO()
            Input = io.StringIO("\x1b[B\r")
        ui = IOInteractive(io=FakeHub(), interactive=True)
        self.assertEqual(ui.SingleSelection(["a", "b"]), "b")


class TestStreamHelpers(unittest.TestCase):
    def test_is_terminal_handles_streams_without_isatty_or_closed(self):
        self.assertFalse(_IsTerminal(object()))
        closed = io.StringIO()
        closed.close()
        self.assertFalse(_IsTerminal(closed))

    def test_read_key_defaults_to_sys_stdin(self):
        with patch("sys.stdin", io.StringIO("\r")):
            self.assertEqual(ReadKey(), Key.ENTER)


class TestKeyDecoding(unittest.TestCase):
    def test_decode(self):
        self.assertEqual(_DecodeSingleChar("\r"), Key.ENTER)
        self.assertEqual(_DecodeSingleChar("\n"), Key.ENTER)
        self.assertEqual(_DecodeSingleChar(" "), Key.SPACE)
        self.assertEqual(_DecodeSingleChar("\x03"), Key.CTRL_C)
        self.assertEqual(_DecodeSingleChar("\x1b"), Key.ESC)
        self.assertEqual(_DecodeSingleChar("k"), Key.UP)
        self.assertEqual(_DecodeSingleChar("j"), Key.DOWN)
        self.assertEqual(_DecodeSingleChar("Y"), Key.YES)
        self.assertEqual(_DecodeSingleChar("n"), Key.NO)
        self.assertEqual(_DecodeSingleChar("z"), Key.OTHER)


class TestConstruction(unittest.TestCase):
    def test_interactive_detected_from_tty(self):
        fake_input = io.StringIO()
        with patch.object(fake_input, "isatty", return_value=True):
            ui = IOInteractive(output=io.StringIO(), input=fake_input)
        self.assertTrue(ui.Interactive)
        ui = IOInteractive(output=io.StringIO(), input=io.StringIO())
        self.assertFalse(ui.Interactive)

    def test_uses_hub_streams(self):
        class FakeHub:
            Output = io.StringIO()
            Input = io.StringIO()
        ui = IOInteractive(io=FakeHub(), interactive=False)
        self.assertIs(ui.Output, FakeHub.Output)
        self.assertIs(ui.Input, FakeHub.Input)

    def test_custom_style(self):
        style = InteractiveStyle(pointer="=>", checked="(*)", unchecked="( )")
        key_iter = iter([Key.SPACE, Key.ENTER])
        out = io.StringIO()
        ui = IOInteractive(keyReader=lambda: next(key_iter), output=out, interactive=True, style=style)
        ui.MultiSelection(["a"])
        self.assertIn("=>", out.getvalue())
        self.assertIn("(*)", out.getvalue())


if __name__ == '__main__':
    unittest.main()
