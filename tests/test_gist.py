"""Tests for GitHub Gist client."""

from unittest.mock import MagicMock, patch

from threads.core.gist import FILE_PREFIX, GIST_PREFIX, GistClient, ThreadInfo


class TestGistClientInit:
    """Tests for GistClient initialization."""

    @patch("threads.core.gist.subprocess.run")
    def test_uses_gh_cli_token(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(stdout="gh-token-123\n", returncode=0)

        client = GistClient()

        assert client.token == "gh-token-123"
        mock_run.assert_called_once()

    @patch("threads.core.gist.subprocess.run")
    @patch.dict("os.environ", {"GITHUB_TOKEN": "env-token-456"})
    def test_falls_back_to_env_var(self, mock_run: MagicMock) -> None:
        from subprocess import CalledProcessError

        mock_run.side_effect = CalledProcessError(1, "gh")

        client = GistClient()

        assert client.token == "env-token-456"

    @patch("threads.core.gist.subprocess.run")
    @patch.dict("os.environ", {"GH_TOKEN": "gh-env-token"}, clear=True)
    def test_uses_gh_token_env(self, mock_run: MagicMock) -> None:
        from subprocess import CalledProcessError

        mock_run.side_effect = CalledProcessError(1, "gh")

        client = GistClient()

        assert client.token == "gh-env-token"

    def test_accepts_explicit_token(self) -> None:
        client = GistClient(token="explicit-token")
        assert client.token == "explicit-token"


class TestGistClientCreateGist:
    """Tests for creating gists."""

    @patch("threads.core.gist.requests.post")
    def test_creates_gist_with_correct_payload(self, mock_post: MagicMock) -> None:
        mock_post.return_value = MagicMock(
            status_code=201,
            json=lambda: {
                "id": "gist-123",
                "html_url": "https://gist.github.com/user/gist-123",
                "created_at": "2025-01-01T10:00:00Z",
                "updated_at": "2025-01-01T10:00:00Z",
                "public": False,
            },
        )

        client = GistClient(token="test-token")
        result = client.create_gist(
            name="my-thread",
            content="# Session\n\nContent here",
            description="Test description",
            public=False,
        )

        mock_post.assert_called_once()
        call_kwargs = mock_post.call_args.kwargs
        assert call_kwargs["json"]["description"] == f"{GIST_PREFIX} Test description"
        assert call_kwargs["json"]["public"] is False
        assert f"{FILE_PREFIX}my-thread.md" in call_kwargs["json"]["files"]

        assert isinstance(result, ThreadInfo)
        assert result.gist_id == "gist-123"
        assert result.name == "my-thread"


class TestGistClientListThreads:
    """Tests for listing threads."""

    @patch("threads.core.gist.requests.get")
    def test_filters_by_prefix(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: [
                {
                    "id": "gist-1",
                    "description": f"{GIST_PREFIX} Thread 1",
                    "html_url": "https://gist.github.com/user/gist-1",
                    "created_at": "2025-01-01T10:00:00Z",
                    "updated_at": "2025-01-01T10:00:00Z",
                    "public": False,
                    "files": {f"{FILE_PREFIX}thread-1.md": {}},
                },
                {
                    "id": "gist-2",
                    "description": "Not a thread gist",
                    "html_url": "https://gist.github.com/user/gist-2",
                    "created_at": "2025-01-01T10:00:00Z",
                    "updated_at": "2025-01-01T10:00:00Z",
                    "public": True,
                    "files": {"other.txt": {}},
                },
            ],
        )

        client = GistClient(token="test-token")
        threads = client.list_threads()

        assert len(threads) == 1
        assert threads[0].gist_id == "gist-1"
        assert threads[0].name == "thread-1"

    @patch("threads.core.gist.requests.get")
    def test_handles_none_description(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: [
                {
                    "id": "gist-1",
                    "description": None,  # Some gists have no description
                    "html_url": "https://gist.github.com/user/gist-1",
                    "created_at": "2025-01-01T10:00:00Z",
                    "updated_at": "2025-01-01T10:00:00Z",
                    "public": False,
                    "files": {},
                },
            ],
        )

        client = GistClient(token="test-token")
        threads = client.list_threads()

        assert len(threads) == 0  # Should not crash, just filter out


class TestGistClientGetGist:
    """Tests for getting a specific gist."""

    @patch("threads.core.gist.requests.get")
    def test_extracts_gist_id_from_url(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"id": "abc123"},
        )

        client = GistClient(token="test-token")
        client.get_gist("https://gist.github.com/user/abc123")

        # Verify the URL was parsed correctly
        call_url = mock_get.call_args.args[0]
        assert call_url.endswith("/gists/abc123")

    @patch("threads.core.gist.requests.get")
    def test_accepts_raw_gist_id(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"id": "abc123"},
        )

        client = GistClient(token="test-token")
        client.get_gist("abc123")

        call_url = mock_get.call_args.args[0]
        assert call_url.endswith("/gists/abc123")


class TestGistClientGetThreadContent:
    """Tests for getting thread content."""

    @patch("threads.core.gist.requests.get")
    def test_extracts_markdown_content(self, mock_get: MagicMock) -> None:
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {
                "id": "gist-123",
                "description": f"{GIST_PREFIX} My Thread",
                "html_url": "https://gist.github.com/user/gist-123",
                "created_at": "2025-01-01T10:00:00Z",
                "updated_at": "2025-01-01T10:00:00Z",
                "public": False,
                "files": {f"{FILE_PREFIX}my-thread.md": {"content": "# Session\n\nContent"}},
            },
        )

        client = GistClient(token="test-token")
        content, info = client.get_thread_content("gist-123")

        assert content == "# Session\n\nContent"
        assert info.name == "my-thread"
        assert info.gist_id == "gist-123"
