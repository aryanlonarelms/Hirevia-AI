"""Find the technologies a resume names. Deterministic text matching: no network, no AI, no caching.

Caching is deliberately absent. Streamlit's caches are shared between sessions and a resume is private.
"""
import re
import unicodedata
from bisect import bisect_right

from careerlens.claim_models import Excerpt, ResumeSkills, SkillMention
from careerlens.skill_catalog import SKILLS

MAX_EXCERPT_CHARS = 160
MAX_EXCERPTS = 3

# URLs and email addresses are not skill statements. The lookbehinds allow one starting point per run of
# characters, which keeps a long unbroken string from taking quadratic time.
_LINK = re.compile(r"(?i:https?://|www\.)\S+|(?<![\w.+\-])[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+"
                   r"|(?<![\w.\-])(?:[\w\-]+\.)+(?:com|org|net|io|dev|app|in|ai|me)/\S*")

# A skills list is found by its label ("Tools:"), its section heading, or a clear skill on the same line.
_LIST_LABEL = re.compile(r"(?i)\b(?:skills?|technologies|stack|tools?|languages?|frameworks?|libraries|databases?|"
                         r"platforms?|proficienc\w+)\b[^:\n]{0,30}:")
_SKILLS_HEADING = re.compile(r"(?i)^\W*(?:(?:technical|core|key)\s+)?(?:skills(?:\s+(?:and|&)\s+\w+)?|technologies|"
                             r"competencies|proficiencies|tech(?:nology)?\s+stack|tools(?:\s+(?:and|&)\s+\w+)?|"
                             r"programming\s+languages)(?:\W*$|:?\s{3,})")  # a second column may follow
_OTHER_HEADING = re.compile(r"(?i)^\W*(?:(?:work|professional)\s+)?(?:experience|employment|education|projects?|"
                            r"summary|objective|profile|certifications?|awards?|achievements?|publications?|"
                            r"interests|hobbies|references|activities|volunteering)\b[^,:]{0,20}$")
# Inside such a line, an ambiguous word must also sit like a list item: "Python, Go" but not "Go to market".
# A wide gap counts too: PDF text keeps the space between columns.
_ITEM_BEFORE = re.compile(r"(?i)(?:^|[,;:/|•·▪●(\[&+]|(?<!\w)[-–—]|\b(?:and|or|nor|in|with|using))\s*$")
_ITEM_AFTER = re.compile(r"(?i)\s*(?:$|[,;/|•·▪●)\].&+(]|[-–—](?=\s)|(?:and|or|nor)\b)")

_CLAUSE_END = re.compile(r"(?i)[.!?;](?=\s|$)|[\n|•▪●]|\b(?:but|however|although|except|whereas)\b")
_NEGATION = re.compile(r"(?i)\b(?:no(?!\w|-|\s*\.\s*\d)|not|neither|never|without|zero|lacks?|lacking|none|unfamiliar|haven't|"
                       r"hasn't|don't|doesn't|didn't|can't|cannot|yet to|interested in learning|"
                       r"(?:want|wish|plan\w*|hope|hoping|looking|eager|keen|aim\w*) to learn)\b"
                       r"(?!\s+(?:only|just)\b)")
_NEGATION_AFTER = re.compile(
    r"(?i)(?:[ \t]+experience)?[ \t]*(?P<sep>[(:\-–—])[ \t]*"
    r"(?:no(?!\w|-)|none\b|nil\b|never\b|not\b(?!\s+(?:only|just)\b))"
)
_DENIAL_AFTER = re.compile(
    r"(?i)(?:[ \t]+(?:is[ \t]+not|isn't)|"
    r"(?:[ \t]*(?:,(?:[ \t]*and)?|and|or)[ \t]*§+){0,8}[ \t]+(?:are[ \t]+not|aren't))"
    r"[ \t]+(?:something I know|a skill I (?:have|possess)|part of my skill ?set|familiar to me)\b"
)
_PAREN_NOTE = re.compile(r"\([^()\n]*\)")
_NEW_ASSERTION = re.compile(r"(?i),\s*(?:proficient in|experienced in|skilled in|using)\s+")
# The only words that may stand between a "no" and the skill it rules out: "no prior hands-on experience with X".
_BRIDGE = frozenset("""
    a an the any my of in with to on at for or nor and as about more yet ever much
    experience experienced exposure knowledge familiarity familiar background expertise proficiency proficient
    skill skills training formal certification certified coursework understanding comfortable prior previous
    professional commercial production practical direct real significant hands hands-on
    have having had been done use used using work worked working build built building write wrote written writing
    develop developed developing program programmed programming deploy deployed deploying learn learned learnt
    learning study studied studying touched line know
""".split())
# Another technology in the same "no X or Y" list, known to the catalog or not.
_LISTED_NAME = re.compile(r"\b[A-Z0-9][\w.+#\-]*(?=\s*(?:[,/]|n?or\b))")
_WRAPPED = re.compile(r"(?i)\b(with|in|of|to|or|and)[ \t]*\n[ \t]*")  # a sentence broken across PDF lines


def _compile():
    """(skill, pattern, needs a list) for every alias."""
    patterns = []
    for spec in SKILLS:
        strong = [f"(?i:{re.escape(a)})" for a in spec.any_case] + [re.escape(a) for a in spec.exact]
        for body in strong:  # "Python3.11" and "HTML5" still count; "JavaScript" is not "Java"
            patterns.append((spec, re.compile(rf"(?<!\w)(?<!\w\.)(?<!@){body}(?:\d+(?:\.\d+)*)?(?![\w+#])(?!\.\w)"),
                             False))
        for alias in {*spec.weak, *(a.upper() for a in spec.exact + spec.weak if a.upper() != a)}:
            initial = r"(?!\.\s*[A-Z])" if len(alias) == 1 else ""  # "John R. Smith" is not the language R
            unless = f"(?!{spec.unless_followed_by})" if spec.unless_followed_by else ""
            patterns.append((spec, re.compile(rf"(?<![\w&'@.\-]){re.escape(alias)}(?![\w+#&'\-])(?!\.\w)"
                                              rf"{initial}{unless}"), True))
    return patterns


_PATTERNS = _compile()


def _normalise(text: str) -> tuple[str, list[int]]:
    """Plain characters for matching, and where each came from in the original.

    PDF text often holds ligatures, soft hyphens or curly apostrophes that would otherwise hide a name.
    """
    chars, origin = [], []
    for index, char in enumerate(text):
        if unicodedata.category(char) == "Cf":
            continue
        for plain in unicodedata.normalize("NFKC", char) if char > "\x7f" else char:
            chars.append("'" if plain in "‘’" else plain)
            origin.append(index)
    return "".join(chars), origin


def _list_lines(lines: list[str]) -> set[int]:
    found, in_section = set(), False
    for number, line in enumerate(lines):
        if _SKILLS_HEADING.match(line):
            in_section = True
        elif _OTHER_HEADING.match(line):
            in_section = False
        if in_section or _LIST_LABEL.search(line):
            found.add(number)
    return found


def _is_list_item(line: str, start: int, end: int) -> bool:
    before = line[:start].rstrip()
    separated = start - len(before) >= 3 or _ITEM_BEFORE.search(before, max(0, len(before) - 12))
    return bool(separated and (line.startswith("   ", end) or _ITEM_AFTER.match(line, end)))


def _negated(skeleton: str, start: int, end: int) -> bool:
    """`skeleton` is the text with every skill name blanked, so names never count as ordinary words."""
    if _DENIAL_AFTER.match(skeleton, end):
        return True
    # "Python (no experience)" qualifies Python, but "Python (no Django)" qualifies Django.
    suffix = _NEGATION_AFTER.match(skeleton, end)
    if suffix:
        note = _PAREN_NOTE.match(skeleton, suffix.start("sep"))
        if not note or "§" not in note.group():
            return True
    before = _WRAPPED.sub(r"\1 ", skeleton[max(0, start - 200):start])
    # A completed parenthesis cannot rule out the next item in a skills list.
    before = _PAREN_NOTE.sub(" ", before)
    clause = _CLAUSE_END.split(before)[-1]
    cues = list(_NEGATION.finditer(clause))
    if not cues:
        return False
    cue = cues[-1]
    between = _LISTED_NAME.sub(" ", clause[cue.end():])
    # In "Java: none, Python: advanced" the rating applies to Java only.
    if cue.group().lower() == "none" and re.search(r"§\s*[:\-–—]\s*$", clause[:cue.start()]):
        return False
    if "§" in between and _NEW_ASSERTION.search(between):
        return False
    # "No experience with Java, SQL is my strongest skill" starts a new clause at SQL.
    if between.rstrip().endswith(",") and re.match(r"(?i)[ \t]+is[ \t]+my\b", skeleton[end:end + 32]):
        return False
    return all(word.lower() in _BRIDGE for word in re.findall(r"[A-Za-z][\w'\-]*", between))


def _excerpt(text: str, start: int, end: int) -> Excerpt:
    """An exact, short piece of the line around text[start:end]."""
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    line_end = len(text) if line_end < 0 else line_end
    right = min(line_end, max(line_start, start - MAX_EXCERPT_CHARS // 2) + MAX_EXCERPT_CHARS)
    left = max(line_start, right - MAX_EXCERPT_CHARS)
    if left > line_start:  # do not cut a word in half
        space = text.find(" ", left, start)
        left = space + 1 if space >= 0 else left
    if right < line_end:
        space = text.rfind(" ", end, right)
        right = space if space >= 0 else right
    return Excerpt(text=text[left:right].strip(), clipped_start=left > line_start, clipped_end=right < line_end)


def _matches(text: str) -> list:
    """(start, end, skill) for every mention, longest first where two overlap."""
    lines = text.split("\n")
    starts = [0]
    for line in lines[:-1]:
        starts.append(starts[-1] + len(line) + 1)
    candidates = [(m.start(), m.end(), needs_list, spec)
                  for spec, pattern, needs_list in _PATTERNS for m in pattern.finditer(text)]
    in_lists = _list_lines(lines) | {bisect_right(starts, c[0]) - 1 for c in candidates if not c[2]}

    accepted, taken = [], 0
    for start, end, needs_list, spec in sorted(candidates, key=lambda c: (c[0], -c[1], c[2])):
        if start < taken:
            continue
        if needs_list:
            number = bisect_right(starts, start) - 1
            if not (number in in_lists and _is_list_item(lines[number], start - starts[number], end - starts[number])):
                continue
        accepted.append((start, end, spec))
        taken = end
    return accepted


def extract_skills(resume: str) -> ResumeSkills:
    """Skills named in the resume, one entry per skill, in the order they first appear."""
    plain, origin = _normalise(resume)
    plain = _LINK.sub(lambda m: "\x00" * len(m.group()), plain)
    matches = _matches(plain)
    skeleton = list(plain)
    for start, end, _ in matches:
        skeleton[start:end] = "§" * (end - start)
    skeleton = "".join(skeleton)
    claimed, negated = {}, {}
    for start, end, spec in matches:
        group = negated if _negated(skeleton, start, end) else claimed
        entry = group.setdefault(spec.key, {"spec": spec, "count": 0, "excerpts": {}})
        entry["count"] += 1
        if len(entry["excerpts"]) < MAX_EXCERPTS:
            excerpt = _excerpt(resume, origin[start], origin[end - 1] + 1)
            entry["excerpts"].setdefault(excerpt.text, excerpt)

    def mentions(group):
        return [SkillMention(key=key, name=e["spec"].name, supported=e["spec"].supported, count=e["count"],
                             excerpts=list(e["excerpts"].values())) for key, e in group.items()]

    # A skill the resume states anywhere is a claim, whatever it says about it elsewhere.
    return ResumeSkills(claimed=mentions(claimed),
                        negated=mentions({k: v for k, v in negated.items() if k not in claimed}))
