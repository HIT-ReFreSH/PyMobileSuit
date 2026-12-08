from typing import Callable, Iterable

from colour import Color

from ...PrintUnit import PrintUnit
from ...Resources import Lang

PromptFormatter = Callable[[Iterable[PrintUnit]], Iterable[PrintUnit]]
"""
represents a generator provides prompt output.
"""


class PromptFormatters:
    """Default prompt formatters."""

    Lightning = '\u26A1'
    """a lightning ⚡ char"""

    RightArrow = ''
    """a right arrow  char"""

    RightTriangle = ''
    """a right triangle  char"""

    Cross = '⨯'
    """a cross ⨯ char"""

    @staticmethod
    def ContrastColor(background: Color) -> Color:
        """
        Choose black or white text for the given background color.

        ``Color.rgb`` returns floats in [0, 1], so the brightness is computed
        with the relative luminance formula instead of comparing with 0x7F.
        """
        r, g, b = background.rgb
        luminance = 0.299 * r + 0.587 * g + 0.114 * b
        return Color('Black') if luminance > 0.5 else Color('White')

    @staticmethod
    def BasicPromptFormatter(origin: Iterable[PrintUnit]) -> Iterable[PrintUnit]:
        """A basic prompt formatter for Mobile Suit."""
        l = []
        # skip empty units first, so that the leading space and the trailing '>'
        # are always added to the first and last visible units
        orgList = [unit for unit in origin if len(unit.Text) > 0]
        for i, unit in enumerate(orgList):
            output = []
            if i == 0:
                output.append(' ')
            output.append(f"[{unit.Text}] ")
            if i == len(orgList) - 1:
                output.append('>')
            l.append(PrintUnit(''.join(output), unit.Foreground, unit.Background))
        return l

    @staticmethod
    def PowerLineFormatter(origin: Iterable[PrintUnit]) -> Iterable[PrintUnit]:
        """A PowerLine themed prompt generator"""
        # skip empty units first, so that every arrow points to the next visible unit
        orgList = [unit for unit in origin if len(unit.Text) > 0]
        # Power line theme uses inverse Background&Foreground
        backGrounds = [p.Foreground or Color('Black') for p in orgList]
        foreGrounds = [p.Background for p in orgList]
        for i in range(len(orgList)):
            if foreGrounds[i] is None:
                foreGrounds[i] = PromptFormatters.ContrastColor(backGrounds[i])

        r = []
        if len(orgList) > 0:
            r.append(PrintUnit(" ", foreGrounds[0], backGrounds[0]))
        for i in range(len(orgList)):

            txt = orgList[i].Text
            if txt.startswith(Lang.Tasks):
                txt = txt.replace(Lang.Tasks, f"{PromptFormatters.Lightning} ", 1)
            r.append(PrintUnit(f"{txt}", foreGrounds[i], backGrounds[i]))
            r.append(PrintUnit(" ", foreGrounds[i], backGrounds[i]))
            r.append(PrintUnit(f"{PromptFormatters.RightTriangle} ", backGrounds[i],
                               backGrounds[i + 1] if i + 1 < len(orgList) else None))

        return r
