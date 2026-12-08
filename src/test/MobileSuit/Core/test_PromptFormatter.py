import unittest

from colour import Color

from ReFreSH.MobileSuit.Core.Services.PromptFormatter import PromptFormatters
from ReFreSH.MobileSuit.PrintUnit import PrintUnit
from ReFreSH.MobileSuit.Resources import Lang


def texts(units):
    return [unit.Text for unit in units]


def same_color(c1, c2):
    if c1 is None or c2 is None:
        return c1 is c2
    return c1.hex_l == c2.hex_l


class TestContrastColor(unittest.TestCase):
    """ContrastColor must pick readable text on light and dark backgrounds."""

    def test_dark_backgrounds_use_white_text(self):
        for name in ['Black', 'Blue', 'Red', 'Purple']:
            with self.subTest(background=name):
                self.assertTrue(same_color(PromptFormatters.ContrastColor(Color(name)), Color('White')))

    def test_light_backgrounds_use_black_text(self):
        """Regression: Color.rgb is in [0, 1], so the old '<= 0x7F' check always chose white."""
        for name in ['White', 'Yellow', 'Cyan', 'Lime']:
            with self.subTest(background=name):
                self.assertTrue(same_color(PromptFormatters.ContrastColor(Color(name)), Color('Black')))


class TestBasicPromptFormatter(unittest.TestCase):

    def test_single_unit(self):
        result = PromptFormatters.BasicPromptFormatter([PrintUnit('demo')])
        self.assertEqual(texts(result), [' [demo] >'])

    def test_multiple_units(self):
        result = PromptFormatters.BasicPromptFormatter([PrintUnit('demo'), PrintUnit('Ok')])
        self.assertEqual(texts(result), [' [demo] ', '[Ok] >'])

    def test_keeps_colors(self):
        result = list(PromptFormatters.BasicPromptFormatter([PrintUnit('demo', Color('Red'), Color('Blue'))]))
        self.assertTrue(same_color(result[0].Foreground, Color('Red')))
        self.assertTrue(same_color(result[0].Background, Color('Blue')))

    def test_trailing_empty_unit_keeps_prompt_end(self):
        """Regression: '>' was lost when the last unit had empty text."""
        result = PromptFormatters.BasicPromptFormatter([PrintUnit('demo'), PrintUnit('')])
        self.assertEqual(texts(result), [' [demo] >'])

    def test_leading_empty_unit_keeps_leading_space(self):
        """Regression: the leading space was lost when the first unit had empty text."""
        result = PromptFormatters.BasicPromptFormatter([PrintUnit(''), PrintUnit('demo')])
        self.assertEqual(texts(result), [' [demo] >'])

    def test_empty_input(self):
        self.assertEqual(list(PromptFormatters.BasicPromptFormatter([])), [])


class TestPowerLineFormatter(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        Lang.Load()

    def test_empty_input(self):
        self.assertEqual(list(PromptFormatters.PowerLineFormatter([])), [])

    def test_inverts_colors_and_ends_with_triangle(self):
        result = list(PromptFormatters.PowerLineFormatter([PrintUnit('demo', Color('Blue'))]))
        self.assertEqual(texts(result), [' ', 'demo', ' ', f'{PromptFormatters.RightTriangle} '])
        # the unit's foreground becomes the background
        self.assertTrue(same_color(result[1].Background, Color('Blue')))
        # the last triangle is drawn in the background color on the default background
        self.assertTrue(same_color(result[3].Foreground, Color('Blue')))
        self.assertIsNone(result[3].Background)

    def test_light_segment_uses_black_text(self):
        """Regression: white text was used on a yellow segment."""
        result = list(PromptFormatters.PowerLineFormatter([PrintUnit('demo', Color('Yellow'))]))
        self.assertTrue(same_color(result[1].Foreground, Color('Black')))

    def test_dark_segment_uses_white_text(self):
        result = list(PromptFormatters.PowerLineFormatter([PrintUnit('demo', Color('Blue'))]))
        self.assertTrue(same_color(result[1].Foreground, Color('White')))

    def test_explicit_background_is_used_as_text_color(self):
        result = list(PromptFormatters.PowerLineFormatter([PrintUnit('demo', Color('Blue'), Color('Yellow'))]))
        self.assertTrue(same_color(result[1].Foreground, Color('Yellow')))

    def test_arrow_points_to_next_visible_segment(self):
        """Regression: an empty unit in the middle made the arrow use the skipped unit's color."""
        units = [PrintUnit('a', Color('Blue')), PrintUnit('', Color('Red')), PrintUnit('b', Color('Lime'))]
        result = list(PromptFormatters.PowerLineFormatter(units))
        self.assertEqual(texts(result).count('a') + texts(result).count('b'), 2)
        first_arrow = result[3]
        self.assertTrue(same_color(first_arrow.Foreground, Color('Blue')))
        self.assertTrue(same_color(first_arrow.Background, Color('Lime')))

    def test_tasks_prefix_is_replaced_by_lightning(self):
        result = list(PromptFormatters.PowerLineFormatter([PrintUnit(f'{Lang.Tasks}2', Color('Blue'))]))
        self.assertEqual(result[1].Text, f'{PromptFormatters.Lightning} 2')


if __name__ == '__main__':
    unittest.main()
