import re
from dataclasses import dataclass

from constants.config import (
    S1_CONTEXT,
    S1_DEFAULT_STYLING,
    S1_STRUCTURE,
    S1_STYLING,
)

STYLINGS = ("casual", "semi-casual", "semi-formal", "formal")
STRUCTURES = ("prose", "lists")
CONTEXTS = ("general", "email")


@dataclass(frozen=True)
class Style:
    styling: str = S1_DEFAULT_STYLING
    structure: str = "prose"
    context: str = "general"
    reason: str = ""

    def control_line(self) -> str:
        return (
            f"[Styling: {self.styling}] "
            f"[Structure: {self.structure}] "
            f"[Context: {self.context}]"
        )


_LIST_DIRECTIVE = re.compile(
    r"^\s*(?:(?:in|as|make (?:it|this)|give me|write|format (?:it|this) as)\s+)?"
    r"(?:a\s+)?(?:bullet(?:ed)?[\s-]*(?:points?|list)|numbered list|checklist|list)"
    r"\s*[,:.;\-–—]\s*",
    re.IGNORECASE,
)
_PROSE_DIRECTIVE = re.compile(
    r"^\s*(?:(?:in|as|make (?:it|this)|write)\s+)?(?:a\s+)?"
    r"(?:paragraph|prose)\s*(?:form|format)?\s*[,:.;\-–—]\s*",
    re.IGNORECASE,
)
_EMAIL_DIRECTIVE = re.compile(
    r"^\s*(?:(?:write|draft|compose|send)\s+)?(?:an?\s+)?"
    r"(?:(formal|casual|quick|short|professional)\s+)?e-?mail"
    r"(?:\s+(?:to|for)\s+[\w' .-]{1,40}?)?\s*[,:.;\-–—]\s*",
    re.IGNORECASE,
)
_STYLING_DIRECTIVE = re.compile(
    r"^\s*(?:(?:make (?:it|this)|keep (?:it|this)|write (?:in|this))\s+)?"
    r"(formal|semi-formal|semi-casual|casual|professional)\s*[,:.;\-–—]\s*",
    re.IGNORECASE,
)

_LIST_PHRASES = re.compile(
    r"\b(?:bullet(?:ed)?[\s-]*(?:points?|list)|as a list|make a list|"
    r"numbered list|to-?do list|shopping list|grocery list|checklist|"
    r"action items?|key (?:points|takeaways)|pros and cons|the following|"
    r"steps are|things to (?:do|buy|get|remember))\b",
    re.IGNORECASE,
)
_ORDINALS = re.compile(
    r"\b(?:first(?:ly)?|second(?:ly)?|third(?:ly)?|fourth(?:ly)?|fifth|"
    r"finally|lastly|next|then)\b"
    r"|\b(?:number|point|step|item|task|reason)\s+(?:one|two|three|four|five|six|\d+)\b",
    re.IGNORECASE,
)
_ITEM_RUN = re.compile(
    r"(?:[\w'’-]+(?:\s[\w'’-]+){0,3},\s+){2,}(?:and\s+|or\s+)?[\w'’-]+(?:\s[\w'’-]+){0,3}",
    re.IGNORECASE,
)
_ITEM_CUE = re.compile(
    r"\b(?:need|buy|get|pick up|bring|pack|include[sd]?|including|such as|"
    r"ingredients|groceries|tasks|todo|to do|things|items|goals|priorities)\b",
    re.IGNORECASE,
)
_IMPERATIVE_SENTENCE = re.compile(
    r"^(?:add|build|buy|call|check|clean|create|deploy|email|fix|get|make|"
    r"move|open|pick|prepare|remove|review|run|send|set|test|update|verify|write)\b",
    re.IGNORECASE,
)

_EMAIL_STRONG = re.compile(
    r"(?:^|[.!?]\s+)dear\s+[a-z]+"
    r"|\bsincerely\b|\b(?:best|kind|warm|warmest)\s+regards\b"
    r"|\byours\s+(?:truly|faithfully|sincerely)\b"
    r"|\bsubject\s+line\b|\bsubject\s*:"
    r"|\bhope this (?:email|message|mail) finds you\b"
    r"|\bplease find attached\b"
    r"|\b(?:write|draft|compose|send)\s+(?:an?\s+|the\s+)?"
    r"(?:quick\s+|short\s+|follow[- ]up\s+)?e-?mail\b",
    re.IGNORECASE,
)
_EMAIL_BODY_CUES = re.compile(
    r"\b(?:let me know|reach out|follow up|following up|circle back|"
    r"circling back|touch base|attached|schedule a (?:call|meeting)|"
    r"per our (?:conversation|discussion|call)|at your earliest convenience|"
    r"looking forward to hearing from you)\b",
    re.IGNORECASE,
)
_GREETING = re.compile(
    r"^\s*(?:hi|hello|hey|dear|good (?:morning|afternoon|evening))\s+[a-z]+(?:\s*[,.!]|\s+i\b)",
    re.IGNORECASE,
)
_SIGNOFF = re.compile(
    r"\b(?:thanks|thank you|best|cheers|regards|talk soon|take care)\b[^.!?]{0,25}[.!?]?\s*$",
    re.IGNORECASE,
)

_FORMAL_STRONG = re.compile(
    r"\bto whom it may concern\b|\bdear\s+(?:sir|madam|mr|mrs|ms|dr|professor)\b"
    r"|\bsincerely\b|\brespectfully\b|\byours\s+(?:faithfully|sincerely)\b"
    r"|\bplease find attached\b|\bpursuant to\b|\bi am writing to\b"
    r"|\bat your earliest convenience\b|\bdo not hesitate to\b"
    r"|\bthank you for your (?:consideration|patience|time)\b",
    re.IGNORECASE,
)
_FORMAL_MODERATE = re.compile(
    r"\b(?:kindly|furthermore|moreover|nevertheless|consequently|therefore|"
    r"regarding|hereby|aforementioned|in accordance with|appreciate your)\b",
    re.IGNORECASE,
)
_SEMI_FORMAL_CUES = re.compile(
    r"\b(?:let me know|circle back|follow up|following up|touch base|"
    r"per our|moving forward|action items|deliverables|timeline|update|"
    r"best regards|kind regards|could you please|would you mind)\b",
    re.IGNORECASE,
)
_CASUAL_STRONG = re.compile(
    r"\b(?:gonna|wanna|gotta|kinda|sorta|dunno|lemme|gimme|yeah|yep|nope|"
    r"nah|lol|lmao|omg|dude|bro|btw|tbh|imo|imho|haha|hehe|yo|sup)\b",
    re.IGNORECASE,
)
_CASUAL_MILD = re.compile(
    r"\b(?:hey|cool|awesome|stuff|super|totally|literally|basically|"
    r"honestly|anyway|pretty much|you guys)\b",
    re.IGNORECASE,
)
_CONTRACTIONS = re.compile(
    r"\b(?:i'm|i've|i'll|i'd|you're|you've|you'll|we're|we've|we'll|"
    r"they're|they've|it's|that's|there's|what's|don't|doesn't|didn't|"
    r"can't|won't|wouldn't|shouldn't|couldn't|isn't|aren't|wasn't|weren't)\b",
    re.IGNORECASE,
)


def _strip_directives(text: str) -> tuple[str, str | None, str | None, str | None]:
    styling = structure = context = None
    for _ in range(3):
        changed = False
        match = _EMAIL_DIRECTIVE.match(text)
        if match:
            tone = (match.group(1) or "").lower()
            if tone in ("formal", "casual"):
                styling = tone
            elif tone == "professional":
                styling = "semi-formal"
            text, context, changed = text[match.end() :], "email", True

        match = _LIST_DIRECTIVE.match(text)
        if match:
            text, structure, changed = text[match.end() :], "lists", True

        match = _PROSE_DIRECTIVE.match(text)
        if match:
            text, structure, changed = text[match.end() :], "prose", True

        match = _STYLING_DIRECTIVE.match(text)
        if match:
            tone = match.group(1).lower()
            styling = "semi-formal" if tone == "professional" else tone
            text, changed = text[match.end() :], True

        if not changed:
            break
    return text.strip(), styling, structure, context


def _detect_structure(text: str) -> tuple[str, str]:
    words = text.split()
    if len(words) < 4:
        return "prose", "short"
    if _LIST_PHRASES.search(text):
        return "lists", "list phrase"

    ordinals = {
        m.group(0).lower()
        for m in _ORDINALS.finditer(text)
        if m.group(0).lower() not in ("then", "next")
    }
    sequence_hits = len(_ORDINALS.findall(text))
    if len(ordinals) >= 3 or (len(ordinals) >= 2 and sequence_hits >= 3):
        return "lists", "enumeration"

    for match in _ITEM_RUN.finditer(text):
        window = text[max(0, match.start() - 80) : match.end()]
        if _ITEM_CUE.search(window):
            return "lists", "item series"

    sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    if len(sentences) >= 3:
        short_imperatives = sum(
            1
            for s in sentences
            if len(s.split()) <= 10 and _IMPERATIVE_SENTENCE.match(s)
        )
        if short_imperatives >= 3:
            return "lists", "imperative series"

    return "prose", ""


def _detect_context(text: str) -> tuple[str, str]:
    if _EMAIL_STRONG.search(text):
        return "email", "email phrase"

    score = 0
    reasons: list[str] = []
    if _GREETING.search(text):
        score += 2
        reasons.append("greeting")
    if _SIGNOFF.search(text[-90:]):
        score += 2
        reasons.append("sign-off")
    if _EMAIL_BODY_CUES.search(text):
        score += 1
        reasons.append("email cue")
    casual_hits = len(_CASUAL_STRONG.findall(text))
    if casual_hits:
        score -= casual_hits * 2

    if score >= 3:
        return "email", " + ".join(reasons)
    return "general", ""


def _detect_styling(text: str, context: str) -> tuple[str, str]:
    score = 0
    reasons: list[str] = []

    formal_strong = len(_FORMAL_STRONG.findall(text))
    formal_mod = len(_FORMAL_MODERATE.findall(text))
    semi_formal = len(_SEMI_FORMAL_CUES.findall(text))
    casual_strong = len(_CASUAL_STRONG.findall(text))
    casual_mild = len(_CASUAL_MILD.findall(text))
    contractions = len(_CONTRACTIONS.findall(text))
    words = len(text.split())

    if formal_strong:
        score += formal_strong * 3
        reasons.append("formal phrase")
    if formal_mod:
        score += formal_mod * 2
        reasons.append("formal wording")
    if semi_formal:
        score += 1
        reasons.append("workplace cue")
    if casual_strong:
        score -= casual_strong * 2
        reasons.append("casual slang")
    if casual_mild:
        score -= casual_mild
        reasons.append("conversational")
    if words >= 12 and contractions >= 2 and formal_strong == 0:
        score -= 1
    elif context == "email" and contractions == 0 and words >= 15:
        score += 1

    if score >= 3:
        return "formal", ", ".join(reasons)
    if score <= -3:
        return "casual", ", ".join(reasons)
    if score <= -1:
        return "semi-casual", ", ".join(reasons)
    if score >= 1 or context == "email":
        return "semi-formal", ", ".join(reasons)
    return S1_DEFAULT_STYLING, ""


def _check(name: str, value: str, allowed: tuple[str, ...]) -> str:
    if value != "auto" and value not in allowed:
        raise ValueError(f"{name}={value!r}: expected 'auto' or one of {allowed}")
    return value


def decide(
    text: str,
    *,
    styling: str | None = None,
    structure: str | None = None,
    context: str | None = None,
) -> tuple[Style, str]:
    """Infer s1-mini Style settings from transcript cues and strip spoken directives."""
    styling = _check("styling", styling or S1_STYLING, STYLINGS)
    structure = _check("structure", structure or S1_STRUCTURE, STRUCTURES)
    context = _check("context", context or S1_CONTEXT, CONTEXTS)

    body, spoken_styling, spoken_structure, spoken_context = _strip_directives(text)
    if not body:
        body = text.strip()
    reasons: list[str] = []

    if context == "auto":
        if spoken_context:
            context = spoken_context
            reasons.append("spoken: email")
        else:
            context, why = _detect_context(body)
            if why:
                reasons.append(why)

    if structure == "auto":
        if spoken_structure:
            structure = spoken_structure
            reasons.append(f"spoken: {spoken_structure}")
        else:
            structure, why = _detect_structure(body)
            if why and structure == "lists":
                reasons.append(why)

    if styling == "auto":
        if spoken_styling:
            styling = spoken_styling
            reasons.append(f"spoken: {spoken_styling}")
        else:
            styling, why = _detect_styling(body, context)
            if why:
                reasons.append(why)

    return Style(styling, structure, context, ", ".join(reasons)), body
