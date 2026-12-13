"""Interactive console UI components (arrow-key selection, multi-selection, confirmation).

Python port of the interactive input components of MobileSuit .NET (``ConsoleInput``).
Only the standard library is used for key capture, so no extra dependency is required:

* Windows: ``msvcrt``
* macOS / Linux: ``termios`` + ``tty`` (raw mode, restored afterwards)

When the input is not an interactive terminal (e.g. redirected or piped), every component
falls back to line-based input, so scripts and tests keep working.
"""
import os
import sys
from typing import Callable, Dict, Iterable, List, Optional, TextIO, TypeVar

T = TypeVar('T')


class Key:
    """Normalized key names returned by key readers."""
    UP = "UP"
    DOWN = "DOWN"
    LEFT = "LEFT"
    RIGHT = "RIGHT"
    YES = "YES"
    NO = "NO"
    ENTER = "ENTER"
    SPACE = "SPACE"
    CTRL_C = "CTRL_C"
    ESC = "ESC"
    OTHER = "OTHER"


def _ReadKeyWindows() -> str:  # pragma: no cover - platform specific
    import msvcrt
    ch = msvcrt.getwch()
    if ch in ("\x00", "\xe0"):  # arrow keys are sent as a two-character sequence
        code = msvcrt.getwch()
        return {"H": Key.UP, "P": Key.DOWN, "K": Key.LEFT, "M": Key.RIGHT}.get(code, Key.OTHER)
    return _DecodeSingleChar(ch)


def _ReadKeyPosix(fd: int) -> str:  # pragma: no cover - platform specific
    import termios
    import tty
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        # Read the file descriptor directly: sys.stdin is buffered and would swallow
        # the rest of an escape sequence, making select() below miss it.
        ch = os.read(fd, 1).decode(errors="ignore")
        if ch == "\x1b":  # escape sequence, e.g. "\x1b[A" for the up arrow
            import select
            if not select.select([fd], [], [], 0.05)[0]:
                return Key.ESC  # a lone Esc key press
            seq = os.read(fd, 2).decode(errors="ignore")
            return _DecodeEscapeSequence(seq)
        return _DecodeSingleChar(ch)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def _ReadKeyFromStream(stream: TextIO) -> str:
    """Read one key from a non-terminal stream (e.g. a pipe or ``io.StringIO``).

    Escape sequences such as ``"\\x1b[A"`` are decoded the same way as on a terminal.
    End of input is treated as a cancellation (``Key.ESC``) so prompts never loop forever.
    """
    ch = stream.read(1)
    if ch == "":
        return Key.ESC
    if ch == "\x1b":
        seq = stream.read(2)
        return _DecodeEscapeSequence(seq) if seq else Key.ESC
    return _DecodeSingleChar(ch)


_ESCAPE_SEQUENCES = {"[A": Key.UP, "[B": Key.DOWN, "[D": Key.LEFT, "[C": Key.RIGHT,
                     "OA": Key.UP, "OB": Key.DOWN, "OD": Key.LEFT, "OC": Key.RIGHT}


def _DecodeEscapeSequence(seq: str) -> str:
    return _ESCAPE_SEQUENCES.get(seq, Key.ESC)


def _DecodeSingleChar(ch: str) -> str:
    if ch in ("\r", "\n"):
        return Key.ENTER
    if ch == " ":
        return Key.SPACE
    if ch == "\x03":
        return Key.CTRL_C
    if ch == "\x1b":
        return Key.ESC
    if ch in ("k", "w"):
        return Key.UP
    if ch in ("j", "s"):
        return Key.DOWN
    if ch in ("y", "Y"):
        return Key.YES
    if ch in ("n", "N"):
        return Key.NO
    return Key.OTHER


def _IsTerminal(stream: TextIO) -> bool:
    try:
        return stream.isatty()
    except (AttributeError, ValueError):
        return False


def ReadKey(stream: Optional[TextIO] = None) -> str:
    """Read ONE key press from ``stream`` (default ``sys.stdin``) and return a ``Key`` name.

    * A terminal is read in raw mode, so the key is returned without waiting for Enter
      (``msvcrt`` on Windows, ``termios`` on macOS/Linux).
    * Any other stream (pipe, file, ``io.StringIO``) is read character by character.
    """
    stream = stream if stream is not None else sys.stdin
    if not _IsTerminal(stream):
        return _ReadKeyFromStream(stream)
    if os.name == "nt":  # pragma: no cover - platform specific
        return _ReadKeyWindows()  # msvcrt always reads the console of this process
    return _ReadKeyPosix(stream.fileno())  # pragma: no cover - needs a real terminal


class InteractiveStyle:
    """ANSI styles used by ``IOInteractive``. Override any field to customize colors."""

    def __init__(self, prompt: str = "\x1b[1;36m", highlight: str = "\x1b[1;32m",
                 normal: str = "", hint: str = "\x1b[2m", pointer: str = ">",
                 checked: str = "[x]", unchecked: str = "[ ]"):
        self.Prompt = prompt
        self.Highlight = highlight
        self.Normal = normal
        self.Hint = hint
        self.Pointer = pointer
        self.Checked = checked
        self.Unchecked = unchecked


_RESET = "\x1b[0m"
_HIDE_CURSOR = "\x1b[?25l"
_SHOW_CURSOR = "\x1b[?25h"
_CLEAR_TO_END = "\x1b[J"


class IOInteractive:
    """Interactive selection components for console applications.

    Args:
        io: Optional ``IIOHub``. Its ``Output``/``Input`` streams are used when given.
        keyReader: Function returning one ``Key`` per call. Defaults to real key capture.
        output: Output stream. Defaults to ``io.Output`` or ``sys.stdout``.
        input: Input stream for line-based fallback. Defaults to ``io.Input`` or ``sys.stdin``.
        interactive: Force interactive (True) or line-based (False) mode.
            Defaults to whether the input is a TTY.
        style: ``InteractiveStyle`` for colors and markers.
    """

    def __init__(self, io=None, keyReader: Optional[Callable[[], str]] = None,
                 output: Optional[TextIO] = None, input: Optional[TextIO] = None,
                 interactive: Optional[bool] = None, style: Optional[InteractiveStyle] = None):
        self.Output = output or (io.Output if io is not None else sys.stdout)
        self.Input = input or (io.Input if io is not None else sys.stdin)
        # The default key reader reads from the selected input stream, not always sys.stdin.
        self.ReadKey = keyReader or (lambda: ReadKey(self.Input))
        if interactive is None:
            interactive = _IsTerminal(self.Input)
        self.Interactive = interactive
        self.Style = style or InteractiveStyle()

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def ParseRange(text: Optional[str]) -> List[int]:
        """Parse a range expression, e.g. ``"1-3 5 7-9"`` -> ``[1, 2, 3, 5, 7, 8, 9]``.

        Groups are separated by spaces (or commas). Duplicates are removed, order is kept.

        Raises:
            ValueError: if a group is not a number or ``a-b`` with ``a <= b``.
        """
        result: List[int] = []
        seen = set()
        if not text:
            return result
        for group in text.replace(",", " ").split():
            parts = group.split("-")
            if len(parts) == 1:
                values: Iterable[int] = [int(parts[0])]
            elif len(parts) == 2:
                low, high = int(parts[0]), int(parts[1])
                if high < low:
                    raise ValueError(f"Invalid range '{group}': end is smaller than start")
                values = range(low, high + 1)
            else:
                raise ValueError(f"Invalid range group '{group}'")
            for v in values:
                if v not in seen:
                    seen.add(v)
                    result.append(v)
        return result

    def _Write(self, text: str) -> None:
        self.Output.write(text)
        self.Output.flush()

    def _ReadLine(self, prompt: str) -> Optional[str]:
        self._Write(prompt)
        try:
            line = self.Input.readline()
        except KeyboardInterrupt:  # Ctrl+C cancels line-based prompts too
            self._Write("\n")
            return None
        if line == "":  # EOF
            return None
        return line.rstrip("\r\n")

    def _Render(self, prompt: str, lines: List[str], hint: str, previousHeight: int) -> int:
        out = []
        if previousHeight:
            out.append(f"\x1b[{previousHeight}F")  # move cursor to the start of the old block
        out.append(_CLEAR_TO_END)
        out.append(f"{self.Style.Prompt}{prompt}{_RESET}\n")
        for line in lines:
            out.append(line + "\n")
        out.append(f"{self.Style.Hint}{hint}{_RESET}\n")
        self._Write("".join(out))
        return len(lines) + 2

    def _Line(self, text: str, active: bool, marker: str = "") -> str:
        pointer = self.Style.Pointer if active else " " * len(self.Style.Pointer)
        color = self.Style.Highlight if active else self.Style.Normal
        marker = f"{marker} " if marker else ""
        return f"{color}{pointer} {marker}{text}{_RESET if color else ''}"

    def _NextKey(self) -> str:
        try:
            return self.ReadKey()
        except KeyboardInterrupt:
            return Key.CTRL_C

    # --------------------------------------------------------------- components
    def SingleSelection(self, options: List[T], prompt: str = "Please select:",
                        serializer: Callable[[T], str] = str) -> Optional[T]:
        """Let the user select ONE item with the arrow keys (up/down) and Enter.

        Returns:
            The selected item, or ``None`` if ``options`` is empty or the user cancels (Ctrl+C/Esc).
        """
        if not options:
            return None
        if not self.Interactive:
            return self._SingleSelectionByLine(options, prompt, serializer)
        index, height = 0, 0
        hint = "(Up/Down to move, Enter to confirm, Ctrl+C to cancel)"
        self._Write(_HIDE_CURSOR)
        try:
            while True:
                lines = [self._Line(serializer(o), i == index) for i, o in enumerate(options)]
                height = self._Render(prompt, lines, hint, height)
                key = self._NextKey()
                if key == Key.UP:
                    index = (index - 1) % len(options)
                elif key == Key.DOWN:
                    index = (index + 1) % len(options)
                elif key == Key.ENTER:
                    return options[index]
                elif key in (Key.CTRL_C, Key.ESC):
                    return None
        finally:
            self._Write(_SHOW_CURSOR)

    def MultiSelection(self, options: List[T], prompt: str = "Please select (multiple):",
                       serializer: Callable[[T], str] = str) -> Optional[List[T]]:
        """Let the user select SEVERAL items: arrow keys to move, Space to toggle, Enter to confirm.

        Returns:
            Selected items in their original order (may be empty), or ``None`` if the user cancels.
        """
        if not options:
            return []
        if not self.Interactive:
            return self._MultiSelectionByLine(options, prompt, serializer)
        index, height = 0, 0
        checked: Dict[int, bool] = {}
        hint = "(Up/Down to move, Space to toggle, Enter to confirm, Ctrl+C to cancel)"
        self._Write(_HIDE_CURSOR)
        try:
            while True:
                lines = [self._Line(serializer(o), i == index,
                                    self.Style.Checked if checked.get(i) else self.Style.Unchecked)
                         for i, o in enumerate(options)]
                height = self._Render(prompt, lines, hint, height)
                key = self._NextKey()
                if key == Key.UP:
                    index = (index - 1) % len(options)
                elif key == Key.DOWN:
                    index = (index + 1) % len(options)
                elif key == Key.SPACE:
                    checked[index] = not checked.get(index, False)
                elif key == Key.ENTER:
                    return [o for i, o in enumerate(options) if checked.get(i)]
                elif key in (Key.CTRL_C, Key.ESC):
                    return None
        finally:
            self._Write(_SHOW_CURSOR)

    def Confirm(self, prompt: str, default_value: Optional[bool] = None) -> Optional[bool]:
        """Ask a Yes/No question. Arrow keys switch between Yes and No; ``y``/``n`` also work.

        Args:
            prompt: Question to show.
            default_value: Initially highlighted answer (and the answer for an empty line
                in line-based mode). ``None`` means "Yes" is highlighted and an answer is required.

        Returns:
            ``True`` for yes, ``False`` for no, ``None`` if the user cancels.
        """
        if not self.Interactive:
            return self._ConfirmByLine(prompt, default_value)
        yes = default_value is not False
        height = 0
        hint = "(Left/Right or Up/Down to switch, y/n, Enter to confirm)"
        self._Write(_HIDE_CURSOR)
        try:
            while True:
                lines = [self._Line("Yes", yes) + "   " + self._Line("No", not yes)]
                height = self._Render(prompt, lines, hint, height)
                key = self._NextKey()
                if key in (Key.UP, Key.DOWN, Key.LEFT, Key.RIGHT):
                    yes = not yes
                elif key == Key.YES:
                    return True
                elif key == Key.NO:
                    return False
                elif key == Key.ENTER:
                    return yes
                elif key in (Key.CTRL_C, Key.ESC):
                    return None
        finally:
            self._Write(_SHOW_CURSOR)

    # ------------------------------------------------------- line-based fallback
    def _PrintNumbered(self, options: List[T], serializer: Callable[[T], str]) -> None:
        for i, o in enumerate(options, start=1):
            self._Write(f"  {i}. {serializer(o)}\n")

    def _SingleSelectionByLine(self, options, prompt, serializer):
        self._Write(prompt + "\n")
        self._PrintNumbered(options, serializer)
        while True:
            line = self._ReadLine("> ")
            if line is None:
                return None
            if line.strip().isdigit() and 1 <= int(line) <= len(options):
                return options[int(line) - 1]
            self._Write(f"Please enter a number between 1 and {len(options)}.\n")

    def _MultiSelectionByLine(self, options, prompt, serializer):
        self._Write(prompt + " (e.g. 1-3 5)\n")
        self._PrintNumbered(options, serializer)
        while True:
            line = self._ReadLine("> ")
            if line is None:
                return None
            try:
                picked = self.ParseRange(line)
            except ValueError:
                picked = None
            if picked is not None and all(1 <= p <= len(options) for p in picked):
                return [options[p - 1] for p in sorted(picked)]
            self._Write(f"Please enter numbers between 1 and {len(options)}, e.g. 1-3 5.\n")

    def _ConfirmByLine(self, prompt, default_value):
        suffix = {True: " [Y/n] ", False: " [y/N] ", None: " [y/n] "}[default_value]
        while True:
            line = self._ReadLine(prompt + suffix)
            if line is None:
                return None
            answer = line.strip().lower()
            if answer in ("y", "yes"):
                return True
            if answer in ("n", "no"):
                return False
            if not answer and default_value is not None:
                return default_value
