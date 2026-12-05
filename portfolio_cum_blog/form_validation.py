import re
import unicodedata
from html.parser import HTMLParser

from django.core.exceptions import ValidationError

_UNSAFE_TAGS = {
    "applet",
    "base",
    "embed",
    "form",
    "iframe",
    "link",
    "math",
    "meta",
    "object",
    "script",
    "style",
    "svg",
}
_VISIBLE_BLOCK_TAGS = {
    "address",
    "article",
    "blockquote",
    "br",
    "dd",
    "div",
    "dl",
    "dt",
    "fieldset",
    "figcaption",
    "figure",
    "footer",
    "form",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "header",
    "hr",
    "li",
    "main",
    "nav",
    "ol",
    "p",
    "pre",
    "section",
    "table",
    "tr",
    "ul",
}
_URI_ATTRIBUTES = {"action", "formaction", "href", "poster", "src", "xlink:href"}
_UNSAFE_CSS = re.compile(r"(?:expression\s*\(|url\s*\(|@import\b)", re.IGNORECASE)


class _SubmissionMarkupValidator(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.has_unsafe_markup = False

    def _inspect(self, tag, attrs):
        if tag in _UNSAFE_TAGS:
            self.has_unsafe_markup = True
            return

        for name, value in attrs:
            value = value or ""
            if name.startswith("on") or name == "srcdoc":
                self.has_unsafe_markup = True
                return
            if name in _URI_ATTRIBUTES:
                normalized_value = "".join(
                    character
                    for character in value
                    if character not in "\t\n\r\f"
                ).lstrip()
                if normalized_value.lower().startswith(
                    ("javascript:", "vbscript:", "data:")
                ):
                    self.has_unsafe_markup = True
                    return
            if name == "style" and _UNSAFE_CSS.search(value):
                self.has_unsafe_markup = True
                return

    def handle_starttag(self, tag, attrs):
        self._inspect(tag, attrs)

    def handle_startendtag(self, tag, attrs):
        self._inspect(tag, attrs)


class _VisibleTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag in _VISIBLE_BLOCK_TAGS:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in _VISIBLE_BLOCK_TAGS:
            self.parts.append(" ")

    def handle_startendtag(self, tag, attrs):
        if tag in _VISIBLE_BLOCK_TAGS:
            self.parts.append(" ")


def validate_submission_content(
    value: str,
    *,
    allow_line_breaks: bool = True,
) -> None:
    allowed_controls = {"\t", "\n", "\r"} if allow_line_breaks else set()
    if any(
        unicodedata.category(character) == "Cc" and character not in allowed_controls
        for character in value
    ):
        raise ValidationError("This field contains unsupported control characters.")

    parser = _SubmissionMarkupValidator()
    parser.feed(value)
    parser.close()
    if parser.has_unsafe_markup:
        raise ValidationError(
            "Scripts and executable markup are not allowed in this field."
        )


def visible_text_length(value: str) -> int:
    parser = _VisibleTextExtractor()
    parser.feed(value)
    parser.close()
    return len(" ".join("".join(parser.parts).split()))


def visible_word_count(value: str) -> int:
    parser = _VisibleTextExtractor()
    parser.feed(value)
    parser.close()
    return len(" ".join("".join(parser.parts).split()).split())
