"""Tests for secret sanitization."""

from threads.core.sanitizer import (
    SanitizeConfig,
    sanitize_content,
    sanitize_file_content,
)


class TestSanitizeContent:
    """Tests for sanitize_content function."""

    def test_redacts_openai_api_key(self) -> None:
        text = "API_KEY=sk-1234567890abcdefghijklmnop"
        result = sanitize_content(text)
        assert "sk-1234567890" not in result
        assert "[REDACTED" in result

    def test_redacts_anthropic_api_key(self) -> None:
        text = "key: sk-ant-api03-abcdefghijklmnopqrstuvwxyz"
        result = sanitize_content(text)
        assert "sk-ant-api03" not in result
        assert "[REDACTED" in result

    def test_redacts_github_token(self) -> None:
        text = "GITHUB_TOKEN=ghp_abcdefghijklmnopqrstuvwxyz1234567890"
        result = sanitize_content(text)
        assert "ghp_" not in result
        assert "[REDACTED" in result

    def test_redacts_aws_access_key(self) -> None:
        text = "aws_access_key_id = AKIAIOSFODNN7EXAMPLE"
        result = sanitize_content(text)
        assert "AKIAIOSFODNN7EXAMPLE" not in result
        assert "[REDACTED" in result

    def test_redacts_generic_password(self) -> None:
        text = 'password="mysupersecretpassword123"'
        result = sanitize_content(text)
        assert "mysupersecretpassword123" not in result
        assert "[REDACTED]" in result

    def test_redacts_jwt_token(self) -> None:
        jwt = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"
        text = f"Authorization: Bearer {jwt}"
        result = sanitize_content(text)
        assert "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9" not in result
        assert "[REDACTED_JWT]" in result

    def test_redacts_private_key(self) -> None:
        text = """-----BEGIN RSA PRIVATE KEY-----
MIIEpAIBAAKCAQEA0Z3VS5JJcds3xfn/ygWyF8K
-----END RSA PRIVATE KEY-----"""
        result = sanitize_content(text)
        assert "MIIEpAIBAAKCAQEA0Z3VS5JJcds3xfn" not in result
        assert "[REDACTED_PRIVATE_KEY]" in result

    def test_redacts_bearer_token(self) -> None:
        text = "Authorization: Bearer abc123def456ghi789jkl012mno345"
        result = sanitize_content(text)
        assert "abc123def456ghi789" not in result
        assert "[REDACTED_TOKEN]" in result

    def test_redacts_url_with_password(self) -> None:
        text = "https://user:secretpassword@api.example.com/endpoint"
        result = sanitize_content(text)
        assert "secretpassword" not in result
        assert "https://user:[REDACTED]@" in result

    def test_preserves_normal_text(self) -> None:
        text = "This is a normal message without any secrets."
        result = sanitize_content(text)
        assert result == text

    def test_disabled_config_skips_sanitization(self) -> None:
        text = "API_KEY=sk-1234567890abcdefghijklmnop"
        config = SanitizeConfig(enabled=False)
        result = sanitize_content(text, config)
        assert result == text

    def test_custom_patterns(self) -> None:
        text = "internal-code: ABC123XYZ"
        config = SanitizeConfig(
            custom_patterns=[
                (r"internal-code:\s*\w+", "internal-code: [CUSTOM_REDACTED]"),
            ]
        )
        result = sanitize_content(text, config)
        assert "ABC123XYZ" not in result
        assert "[CUSTOM_REDACTED]" in result


class TestSanitizeFileContent:
    """Tests for sanitize_file_content function."""

    def test_env_file_aggressive_redaction(self) -> None:
        content = """DATABASE_URL=postgres://user:pass@localhost/db
SECRET_KEY=abc123
DEBUG=true
APP_NAME=myapp"""
        result = sanitize_file_content(content, ".env")
        assert "postgres://user:pass" not in result
        assert "abc123" not in result
        # Non-secret looking vars should also be redacted in .env files
        assert "DATABASE_URL=[REDACTED]" in result
        assert "SECRET_KEY=[REDACTED]" in result

    def test_credentials_file_aggressive_redaction(self) -> None:
        content = "AWS_ACCESS_KEY=AKIAEXAMPLE123"
        result = sanitize_file_content(content, "credentials.json")
        assert "AKIAEXAMPLE123" not in result

    def test_normal_file_standard_redaction(self) -> None:
        content = "API_KEY=sk-1234567890abcdefghijklmnop"
        result = sanitize_file_content(content, "config.py")
        assert "sk-1234567890" not in result


class TestMultipleSecrets:
    """Tests for content with multiple secrets."""

    def test_redacts_multiple_different_secrets(self) -> None:
        text = """
        OPENAI_KEY=sk-abcdefghijklmnopqrstuvwxyz
        GITHUB_TOKEN=ghp_1234567890abcdefghijklmnopqrstuvwxyz
        password=supersecret123
        """
        result = sanitize_content(text)
        assert "sk-abcdef" not in result
        assert "ghp_" not in result
        assert "supersecret123" not in result

    def test_preserves_structure(self) -> None:
        text = """# Configuration
API_KEY=sk-1234567890abcdefghijklmnop
DEBUG=true
"""
        result = sanitize_content(text)
        assert "# Configuration" in result
        assert "DEBUG=true" in result
        assert "sk-1234567890" not in result
