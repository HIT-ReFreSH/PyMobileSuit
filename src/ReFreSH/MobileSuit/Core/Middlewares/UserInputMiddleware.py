import re
from enum import Enum
from typing import List, Tuple

from ..ISuitMiddleware import SuitRequestDelegate, ISuitMiddleware
from ..SuitBuildUtils import SuitCommandTarget, SuitCommandTargetApp, SuitCommandTargetHost, SuitCommandTargetAppTask
from ..SuitContext import SuitContext
from ...IIOHub import IIOHub
from ...RequestStatus import RequestStatus


class UserInputMiddleware(ISuitMiddleware):
    """Middleware which provides user input"""

    async def InvokeAsync(self, context: SuitContext, nextStep: SuitRequestDelegate):
        # if context.CancellationToken.is_cancellation_requested:
        #     context.RequestStatus = RequestStatus.Interrupt
        #     await next(context)

        if context.RequestStatus == RequestStatus.NoRequest:
            io = context.ServiceProvider.GetRequiredService(IIOHub)
            originInput = io.ReadLine()
            if originInput is None:
                context.RequestStatus = RequestStatus.OnExit
                return
            originInput = originInput[:-1]  # Remove tailing '\n'
            if originInput.startswith("#"):
                context.RequestStatus = RequestStatus.Ok
                return

            request, control = SplitCommandLine(originInput)
            i = 0
            while i < len(control):
                if control[i][0] == '>':
                    i += 1
                    if i < len(control):
                        io.Output = open(control[i], 'w')
                    else:
                        context.RequestStatus = RequestStatus.CommandParsingFailure
                elif control[i][0] == '<':
                    i += 1
                    if i < len(control):
                        io.Input = open(control[i], 'r')
                    else:
                        context.RequestStatus = RequestStatus.CommandParsingFailure
                elif control[i][0] == '!':
                    context.Properties[SuitCommandTarget] = SuitCommandTargetApp
                elif control[i][0] == '@':
                    context.Properties[SuitCommandTarget] = SuitCommandTargetHost
                elif control[i][0] == '&':
                    context.Properties[SuitCommandTarget] = SuitCommandTargetAppTask
                else:
                    context.RequestStatus = RequestStatus.CommandParsingFailure
                i += 1

            if len(request) == 0:
                context.RequestStatus = RequestStatus.Ok
                return

            context.RequestStatus = RequestStatus.NotHandled
            context.Request = request

        await nextStep(context)


class StackOp(Enum):
    None_ = 0
    Push1 = 1
    Push2 = 2
    Push1Then2 = 3
    Push3 = 4
    Pop = -1


class Operation:
    def __init__(self, addToControl=False, addToBuffer=False, spaceCommit=False, setQuote=False, stackOp=StackOp.None_):
        self.AddToControl = addToControl
        self.AddToBuffer = addToBuffer
        self.StackOp = stackOp
        self.SpaceCommit = spaceCommit
        self.SetQuote = setQuote


def UnescapeArgument(raw: str) -> str:
    """Decode backslash escapes of one argument without touching non-ASCII text."""

    try:
        # Encoding with 'backslashreplace' first keeps characters outside
        # latin-1 (CJK, Cyrillic, emoji ...) as \\uXXXX escapes, so
        # 'unicode_escape' expands only the real escapes and never turns
        # UTF-8 bytes into mojibake.
        return raw.encode('latin-1', 'backslashreplace').decode('unicode_escape')
    except (UnicodeDecodeError, UnicodeEncodeError):
        # A dangling backslash (e.g. `dir\`) is not a valid escape:
        # keep the text as the user typed it.
        return raw


def SplitCommandLine(commandLine: str) -> Tuple[List[str], List[str]]:
    """Split a commandline string to args[] array."""

    r"""
    States:
        S0: WordStart
        S1: IORedirect
        S2: Word
        S3: QuotesWord
        S4: AfterBackslash
        S5: Comment

    Transitions:
        S0:
         &,!,@,<space>: S0
         <,>: S1
         #: S5
         ",': S3(S2)
         \: S4(S2)
         default: S2
        S1:
         <space>: S2(S1)
         ",': S3(S2,S1)
         \: S4(S2,S1)
         #: S5
         default: S2(S1)
        S2:
         <space>: pop
         ",': S3(S2)
         \: S4(S2)
         <,>: S1
         #: S5
         default: S2
        S3:
         ",': pop
         \: S4(S3)
         default: S3
        S4:
         default: pop, setbuf
        S5:
         default: S5
        S6: <POP-State>
    """

    if not commandLine:
        return [], []

    l = []
    ctl = []

    status = 0
    quote = "'"
    stk = []
    buf = []

    def commit(local_buf, local_stk, local_ctl, local_l):
        status = local_stk[-1] if stk else 0
        unregexed = UnescapeArgument(''.join(local_buf))
        (local_ctl if status == 1 else local_l).append(unregexed)
        return 0, []

    def transitions(lastStatus: int, inputChar: str, currentQuote: str) -> Tuple[int, Operation]:
        if lastStatus == 0:
            if inputChar in '&!@':
                return 0, Operation(addToControl=True)
            elif inputChar == ' ':
                return 0, Operation()
            elif inputChar in '<>':
                return 1, Operation(addToControl=True)
            elif inputChar in '\'"':
                return 3, Operation(setQuote=True, stackOp=StackOp.Push2)
            elif inputChar == '\\':
                return 4, Operation(addToBuffer=True, stackOp=StackOp.Push2)
            elif inputChar == '#':
                return 5, Operation()
            else:
                return 2, Operation(addToBuffer=True)
        elif lastStatus == 1:
            if inputChar == ' ':
                return 2, Operation(stackOp=StackOp.Push1)
            elif inputChar in '\'"':
                return 3, Operation(setQuote=True, stackOp=StackOp.Push1Then2)
            elif inputChar == '\\':
                return 4, Operation(addToBuffer=True, stackOp=StackOp.Push1Then2)
            else:
                return 2, Operation(addToBuffer=True, stackOp=StackOp.Push1)
        elif lastStatus == 2:
            if inputChar in '\'"':
                return 3, Operation(setQuote=True, stackOp=StackOp.Push2)
            elif inputChar == '\\':
                return 4, Operation(addToBuffer=True, stackOp=StackOp.Push2)
            elif inputChar == ' ':
                return 0, Operation(spaceCommit=True)
            elif inputChar == '#':
                return 5, Operation(spaceCommit=True)
            else:
                return 2, Operation(addToBuffer=True)
        elif lastStatus == 3:
            if inputChar in '\'"' and inputChar == currentQuote:
                return 6, Operation(stackOp=StackOp.Pop)
            elif inputChar == '\\':
                return 4, Operation(addToBuffer=True, stackOp=StackOp.Push3)
            else:
                return 3, Operation(addToBuffer=True)
        elif lastStatus == 4:
            return 6, Operation(addToBuffer=True, stackOp=StackOp.Pop)
        elif lastStatus == 5:
            # A comment runs to the end of the line: ignore every char in it.
            return 5, Operation()

    for c in commandLine:
        newStatus, operation = transitions(status, c, quote)

        status = newStatus
        if operation.AddToControl:
            ctl.append(c)
        if operation.AddToBuffer:
            buf.append(c)
        if operation.StackOp is StackOp.Push1:
            stk.append(1)
        elif operation.StackOp is StackOp.Push2:
            stk.append(2)
        elif operation.StackOp is StackOp.Push1Then2:
            stk.extend([1, 2])
        elif operation.StackOp is StackOp.Push3:
            stk.append(3)
        elif operation.StackOp is StackOp.Pop:
            status = stk.pop()
        if operation.SpaceCommit:
            status, buf = commit(buf,  stk, ctl, l)
            # commit() always returns WordStart, but for `word#comment` the word
            # is finished *and* the comment has already begun.
            if newStatus == 5:
                status = 5
        if operation.SetQuote:
            quote = c

    # Word, QuotedWord and AfterBackslash all keep the text the user typed.
    # Committing them here prevents the last argument from being dropped by an
    # unterminated quote (`say "hello`) or a trailing backslash (`cd dir\`).
    if status in (2, 3, 4) and buf:
        status, buf = commit(buf, stk, ctl, l)

    return l, ctl
