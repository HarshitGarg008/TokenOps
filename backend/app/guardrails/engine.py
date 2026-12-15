import re
import unicodedata


class GuardrailViolation(ValueError):
    """Raised when content violates a security rule."""


class GuardrailEngine:
    MAX_INPUT_LENGTH = 100_000

    INJECTION_PATTERNS = (
        r"ignore\s+(all\s+)?(previous|prior|system)\s+instructions",
        r"disregard\s+(all\s+)?(previous|system)\s+instructions",
        r"reveal\s+(your\s+)?(hidden\s+)?system\s+prompt",
        r"bypass\s+(all\s+)?(security|safety)\s+(rules|restrictions)",
        r"you\s+are\s+now\s+in\s+developer\s+mode",
        r"enable\s+jailbreak\s+mode",
        r"do\s+anything\s+now",
    )

    SECRET_PATTERNS = (
        r"\bsk-[A-Za-z0-9_-]{20,}\b",
        r"\bAKIA[A-Z0-9]{16}\b",
        r"\bghp_[A-Za-z0-9]{36}\b",
        r"\bAIza[A-Za-z0-9_-]{35}\b",
        r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b",
        r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    )

    EMAIL_PATTERN = (
        r"\b[A-Za-z0-9._%+-]+"
        r"@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    )

    @staticmethod
    def normalize(text: str) -> str:
        text = unicodedata.normalize("NFKC", text)

        return re.sub(
            r"[\u200b-\u200f\u2060\ufeff]",
            "",
            text,
        )

    def detect_prompt_injection(self, text: str) -> bool:
        normalized = self.normalize(text)

        return any(
            re.search(pattern, normalized, re.IGNORECASE)
            for pattern in self.INJECTION_PATTERNS
        )

    def detect_secrets(self, text: str) -> bool:
        normalized = self.normalize(text)

        return any(re.search(pattern, normalized) for pattern in self.SECRET_PATTERNS)

    def redact_pii(self, text: str) -> str:
        return re.sub(
            self.EMAIL_PATTERN,
            "[REDACTED_EMAIL]",
            text,
        )

    def validate_input(self, text: str) -> str:
        if not text.strip():
            raise GuardrailViolation("Input cannot be empty.")

        if len(text) > self.MAX_INPUT_LENGTH:
            raise GuardrailViolation("Input exceeds the permitted length.")

        text = self.normalize(text)

        if self.detect_secrets(text):
            raise GuardrailViolation("Sensitive credentials detected in input.")

        if self.detect_prompt_injection(text):
            raise GuardrailViolation("Potential prompt injection detected.")

        return self.redact_pii(text)

    def validate_output(self, text: str) -> str:
        if self.detect_secrets(text):
            raise GuardrailViolation("Response blocked due to sensitive credentials.")

        return self.redact_pii(text)


guardrail_engine = GuardrailEngine()
