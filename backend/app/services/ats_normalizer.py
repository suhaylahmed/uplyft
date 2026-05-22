import re
import unicodedata


class ATSNormalizer:
    """Normalize text for maximum ATS parser compatibility."""

    REPLACEMENTS = {
        "\u2013": "-",   # en-dash
        "\u2014": "-",   # em-dash
        "\u2018": "'",   # left single curly quote
        "\u2019": "'",   # right single curly quote
        "\u201c": '"',   # left double curly quote
        "\u201d": '"',   # right double curly quote
        "\u2026": "...", # ellipsis
        "\u00a0": " ",   # non-breaking space
        "\u200b": "",    # zero-width space
        "\u200c": "",    # zero-width non-joiner
        "\u200d": "",    # zero-width joiner
        "\ufeff": "",    # byte order mark
        "\u2022": "-",   # bullet point
        "\u25cf": "-",   # black circle bullet
        "\u25cb": "-",   # white circle bullet
    }

    def normalize(self, text: str) -> str:
        """Full ATS normalization pipeline."""
        text = self._replace_special_chars(text)
        text = self._normalize_unicode(text)
        text = self._clean_whitespace(text)
        return text

    def _replace_special_chars(self, text: str) -> str:
        for old, new in self.REPLACEMENTS.items():
            text = text.replace(old, new)
        return text

    def _normalize_unicode(self, text: str) -> str:
        return (
            unicodedata.normalize("NFKD", text)
            .encode("ascii", "ignore")
            .decode("ascii")
        )

    def _clean_whitespace(self, text: str) -> str:
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def normalize_html(self, html: str) -> str:
        """Normalize text content in HTML while preserving tags."""

        def replace_text(match):
            return self.normalize(match.group(0))

        return re.sub(r"(?<=>)[^<]+(?=<)", replace_text, html)
