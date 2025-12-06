"""GitHub Gist API client."""

import os
import subprocess
from dataclasses import dataclass
from typing import Any

import requests

GIST_PREFIX = "[Claude Thread]"
FILE_PREFIX = "claude-thread-"


@dataclass
class ThreadInfo:
    """Information about a saved thread."""

    gist_id: str
    name: str
    description: str
    url: str
    created_at: str
    updated_at: str
    public: bool


class GistClient:
    """Client for GitHub Gist API operations."""

    BASE_URL = "https://api.github.com"

    def __init__(self, token: str | None = None) -> None:
        self.token = token or self._get_token()

    def _get_token(self) -> str:
        """Get GitHub token from gh CLI or environment."""
        # Try gh CLI first (recommended)
        try:
            result = subprocess.run(
                ["gh", "auth", "token"],
                capture_output=True,
                text=True,
                check=True,
            )
            token = result.stdout.strip()
            if token:
                return token
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

        # Fall back to environment variable
        env_token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if env_token:
            return env_token

        raise RuntimeError(
            "GitHub authentication required.\n"
            "Either run 'gh auth login' or set GITHUB_TOKEN environment variable."
        )

    def _headers(self) -> dict[str, str]:
        """Get request headers with authentication."""
        return {
            "Authorization": f"token {self.token}",
            "Accept": "application/vnd.github.v3+json",
        }

    def create_gist(
        self,
        name: str,
        content: str,
        description: str = "",
        public: bool = False,
    ) -> ThreadInfo:
        """Create a new GitHub Gist.

        Args:
            name: Thread name (used for filename)
            content: Markdown content
            description: Optional description
            public: Whether gist should be public

        Returns:
            ThreadInfo with gist details
        """
        filename = f"{FILE_PREFIX}{name}.md"
        full_description = (
            f"{GIST_PREFIX} {description}" if description else f"{GIST_PREFIX} {name}"
        )

        response = requests.post(
            f"{self.BASE_URL}/gists",
            headers=self._headers(),
            json={
                "description": full_description,
                "public": public,
                "files": {filename: {"content": content}},
            },
        )
        response.raise_for_status()
        data: dict[str, Any] = response.json()

        return ThreadInfo(
            gist_id=str(data["id"]),
            name=name,
            description=description,
            url=str(data["html_url"]),
            created_at=str(data["created_at"]),
            updated_at=str(data["updated_at"]),
            public=bool(data["public"]),
        )

    def list_threads(self, limit: int = 100) -> list[ThreadInfo]:
        """List all thread gists.

        Returns only gists that have the [Claude Thread] prefix.
        """
        response = requests.get(
            f"{self.BASE_URL}/gists",
            headers=self._headers(),
            params={"per_page": limit},
        )
        response.raise_for_status()

        threads = []
        gists: list[dict[str, Any]] = response.json()
        for gist in gists:
            desc = gist.get("description") or ""
            if not desc.startswith(GIST_PREFIX):
                continue

            name = self._extract_name_from_gist(gist)
            clean_desc = desc[len(GIST_PREFIX) :].strip()

            threads.append(
                ThreadInfo(
                    gist_id=str(gist["id"]),
                    name=name,
                    description=clean_desc,
                    url=str(gist["html_url"]),
                    created_at=str(gist["created_at"]),
                    updated_at=str(gist["updated_at"]),
                    public=bool(gist["public"]),
                )
            )

        return threads

    def _extract_name_from_gist(self, gist: dict[str, Any]) -> str:
        """Extract thread name from gist files."""
        files = gist.get("files", {})
        for filename in files:
            if filename.startswith(FILE_PREFIX) and filename.endswith(".md"):
                return str(filename[len(FILE_PREFIX) : -3])
        return str(gist["id"])[:8]

    def get_gist(self, gist_id: str) -> dict[str, Any]:
        """Get a specific gist by ID."""
        # Handle full URL
        if "gist.github.com" in gist_id:
            gist_id = gist_id.rstrip("/").split("/")[-1]

        response = requests.get(
            f"{self.BASE_URL}/gists/{gist_id}",
            headers=self._headers(),
        )
        response.raise_for_status()
        result: dict[str, Any] = response.json()
        return result

    def get_thread_content(self, gist_id: str) -> tuple[str, ThreadInfo]:
        """Get thread content and info from a gist.

        Returns:
            Tuple of (markdown_content, ThreadInfo)
        """
        gist = self.get_gist(gist_id)

        content = ""
        name = ""

        files: dict[str, Any] = gist.get("files", {})
        for filename, file_data in files.items():
            if filename.startswith(FILE_PREFIX) and filename.endswith(".md"):
                content = str(file_data.get("content", ""))
                name = str(filename[len(FILE_PREFIX) : -3])
                break

        if not content:
            first_file: dict[str, Any] = next(iter(files.values()), {})
            content = str(first_file.get("content", ""))

        desc = str(gist.get("description") or "")
        clean_desc = desc[len(GIST_PREFIX) :].strip() if desc.startswith(GIST_PREFIX) else desc

        info = ThreadInfo(
            gist_id=str(gist["id"]),
            name=name or str(gist["id"])[:8],
            description=clean_desc,
            url=str(gist["html_url"]),
            created_at=str(gist["created_at"]),
            updated_at=str(gist["updated_at"]),
            public=bool(gist["public"]),
        )

        return content, info
