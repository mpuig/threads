"""Sanitize sensitive data from session content."""

import re
from dataclasses import dataclass, field

# Common secret patterns: (pattern, replacement)
DEFAULT_PATTERNS: list[tuple[str, str]] = [
    # OpenAI / Anthropic API keys
    (r"sk-[a-zA-Z0-9]{20,}", "[REDACTED_API_KEY]"),
    (r"sk-ant-[a-zA-Z0-9\-]{20,}", "[REDACTED_ANTHROPIC_KEY]"),
    # GitHub tokens
    (r"ghp_[a-zA-Z0-9]{36,}", "[REDACTED_GITHUB_TOKEN]"),
    (r"gho_[a-zA-Z0-9]{36,}", "[REDACTED_GITHUB_TOKEN]"),
    (r"ghs_[a-zA-Z0-9]{36,}", "[REDACTED_GITHUB_TOKEN]"),
    (r"ghr_[a-zA-Z0-9]{36,}", "[REDACTED_GITHUB_TOKEN]"),
    # AWS keys
    (r"AKIA[0-9A-Z]{16}", "[REDACTED_AWS_KEY]"),
    (
        r"(?i)aws[_-]?secret[_-]?access[_-]?key\s*[:=]\s*['\"]?([A-Za-z0-9/+=]{40})['\"]?",
        "[REDACTED_AWS_SECRET]",
    ),
    # Generic key=value patterns (case insensitive)
    (
        r"(?i)(password|passwd|pwd|secret|token|api_key|apikey|api-key|auth_token|access_token|private_key)(\s*[:=]\s*['\"]?)([^\s'\"]{8,})",
        r"\1\2[REDACTED]",
    ),
    # JWT tokens
    (r"eyJ[a-zA-Z0-9_-]*\.eyJ[a-zA-Z0-9_-]*\.[a-zA-Z0-9_-]*", "[REDACTED_JWT]"),
    # Private keys (PEM format)
    (
        r"-----BEGIN [A-Z ]+ PRIVATE KEY-----[\s\S]*?-----END [A-Z ]+ PRIVATE KEY-----",
        "[REDACTED_PRIVATE_KEY]",
    ),
    # Bearer tokens in headers
    (r"(?i)(bearer\s+)([a-zA-Z0-9_\-\.]{20,})", r"\1[REDACTED_TOKEN]"),
    # Basic auth in URLs
    (r"(https?://)([^:]+):([^@]+)@", r"\1\2:[REDACTED]@"),
    # .env file patterns
    (
        r"(?m)^([A-Z_]+(?:_KEY|_SECRET|_TOKEN|_PASSWORD|_API|_AUTH)[A-Z_]*)\s*=\s*(.+)$",
        r"\1=[REDACTED]",
    ),
]


@dataclass
class SanitizeConfig:
    """Configuration for content sanitization."""

    enabled: bool = True
    patterns: list[tuple[str, str]] = field(default_factory=lambda: list(DEFAULT_PATTERNS))
    custom_patterns: list[tuple[str, str]] = field(default_factory=list)


def sanitize_content(text: str, config: SanitizeConfig | None = None) -> str:
    """Remove or mask sensitive data from text.

    Args:
        text: The content to sanitize
        config: Optional sanitization config. Uses defaults if not provided.

    Returns:
        Sanitized text with secrets replaced by placeholders.
    """
    if config is None:
        config = SanitizeConfig()

    if not config.enabled:
        return text

    all_patterns = config.patterns + config.custom_patterns

    for pattern, replacement in all_patterns:
        try:
            text = re.sub(pattern, replacement, text)
        except re.error:
            # Skip invalid patterns
            continue

    return text


def sanitize_file_content(text: str, filename: str, config: SanitizeConfig | None = None) -> str:
    """Sanitize content with additional file-specific handling.

    Applies extra caution for known sensitive file types.
    """
    sensitive_files = {".env", "credentials", "secrets", ".pem", ".key", "id_rsa", "id_ed25519"}

    # Check if this is a sensitive file
    filename_lower = filename.lower()
    is_sensitive = any(s in filename_lower for s in sensitive_files)

    if is_sensitive:
        # For sensitive files, redact more aggressively
        lines = text.split("\n")
        sanitized_lines = []
        for line in lines:
            # Redact any line that looks like key=value in sensitive files
            if re.match(r"^[A-Z_][A-Z0-9_]*\s*=", line):
                key = line.split("=")[0].strip()
                sanitized_lines.append(f"{key}=[REDACTED]")
            else:
                sanitized_lines.append(line)
        text = "\n".join(sanitized_lines)

    # Apply standard sanitization
    return sanitize_content(text, config)
