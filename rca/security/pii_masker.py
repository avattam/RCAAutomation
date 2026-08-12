"""Reversible PII tokenization module for data privacy compliance."""

import re
from typing import Dict, Tuple


class PIIMasker:
    """Anonymizes PII items in input strings using synthetic token placeholders."""

    EMAIL_REGEX = r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
    PHONE_REGEX = r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"
    IPV4_REGEX = r"\b(?:\d{1,3}\.){3}\d{1,3}\b"
    SSN_REGEX = r"\b\d{3}-\d{2}-\d{4}\b"
    CREDIT_CARD_REGEX = r"\b(?:\d{4}[-\s]?){3}\d{4}\b"

    def __init__(self):
        self._mapping: Dict[str, str] = {}  # token -> original_value
        self._counter: int = 1

    def mask(self, text: str) -> Tuple[str, Dict[str, str]]:
        """
        Mask PII items in text and return masked text along with mapping dict.
        """
        masked_text = text

        # Function to generate unique tokens
        def replace_match(match: re.Match, token_prefix: str) -> str:
            original_val = match.group(0)
            # Reuse token if value already mapped
            for token, mapped_val in self._mapping.items():
                if mapped_val == original_val:
                    return token
            token = f"<{token_prefix}_{self._counter}>"
            self._counter += 1
            self._mapping[token] = original_val
            return token

        # Mask Emails
        masked_text = re.sub(
            self.EMAIL_REGEX,
            lambda m: replace_match(m, "MASKED_EMAIL"),
            masked_text
        )

        # Mask SSNs
        masked_text = re.sub(
            self.SSN_REGEX,
            lambda m: replace_match(m, "MASKED_SSN"),
            masked_text
        )

        # Mask Credit Cards
        masked_text = re.sub(
            self.CREDIT_CARD_REGEX,
            lambda m: replace_match(m, "MASKED_CARD"),
            masked_text
        )

        # Mask IPv4 addresses
        masked_text = re.sub(
            self.IPV4_REGEX,
            lambda m: replace_match(m, "MASKED_IP"),
            masked_text
        )

        # Mask Phone numbers
        masked_text = re.sub(
            self.PHONE_REGEX,
            lambda m: replace_match(m, "MASKED_PHONE"),
            masked_text
        )

        return masked_text, self._mapping.copy()

    def unmask(self, masked_text: str, mapping: Dict[str, str] = None) -> str:
        """
        Restore original PII items from masked text using mapping dict.
        """
        map_to_use = mapping if mapping is not None else self._mapping
        unmasked = masked_text
        for token, original in map_to_use.items():
            unmasked = unmasked.replace(token, original)
        return unmasked
