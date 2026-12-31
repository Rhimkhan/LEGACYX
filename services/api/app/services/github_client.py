"""Async HTTP client wrapping real GitHub OAuth & REST APIs (least-privilege)."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

import httpx
from fastapi import status

from app.core.config import Settings
from app.core.exceptions import AppError

GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"  # noqa: S105


class GitHubClient:
    """Thin async GitHub REST client. Never logs or returns authorization headers."""

    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._transport = transport

    def build_authorize_url(self, *, state: str) -> str:
        if not self._settings.github_client_id:
            raise AppError(
                "GitHub OAuth client ID is not configured.",
                code="GITHUB_OAUTH_NOT_CONFIGURED",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        params = {
            "client_id": self._settings.github_client_id,
            "redirect_uri": self._settings.github_oauth_redirect_uri,
            "scope": self._settings.github_oauth_scopes,
            "state": state,
        }
        return f"{GITHUB_AUTHORIZE_URL}?{urlencode(params)}"

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            timeout=self._settings.github_request_timeout_seconds,
            transport=self._transport,
            follow_redirects=True,
        )

    @staticmethod
    def _headers(access_token: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    async def exchange_code_for_token(self, *, code: str) -> tuple[str, str]:
        """Exchange an OAuth authorization code for (access_token, scope)."""
        if not self._settings.github_client_id or not self._settings.github_client_secret:
            raise AppError(
                "GitHub OAuth credentials are not configured.",
                code="GITHUB_OAUTH_NOT_CONFIGURED",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        async with self._client() as client:
            response = await client.post(
                GITHUB_TOKEN_URL,
                headers={"Accept": "application/json"},
                data={
                    "client_id": self._settings.github_client_id,
                    "client_secret": self._settings.github_client_secret,
                    "code": code,
                    "redirect_uri": self._settings.github_oauth_redirect_uri,
                },
            )
        if response.status_code >= 400:
            raise AppError(
                "GitHub OAuth token exchange failed.",
                code="GITHUB_OAUTH_EXCHANGE_FAILED",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
        data = response.json()
        token = data.get("access_token")
        if not token:
            raise AppError(
                "GitHub did not return an access token.",
                code="GITHUB_OAUTH_EXCHANGE_FAILED",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        return str(token), str(data.get("scope", ""))

    async def _get_json(
        self,
        *,
        access_token: str,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> Any:
        url = f"{self._settings.github_api_base_url.rstrip('/')}{path}"
        async with self._client() as client:
            response = await client.get(url, headers=self._headers(access_token), params=params)
        if response.status_code == 401:
            raise AppError(
                "GitHub authorization is invalid or revoked. Reconnect your account.",
                code="GITHUB_TOKEN_INVALID",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        if response.status_code == 404:
            raise AppError(
                "Requested GitHub resource was not found or is not accessible.",
                code="GITHUB_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if response.status_code >= 400:
            raise AppError(
                f"GitHub API request failed (HTTP {response.status_code}).",
                code="GITHUB_API_ERROR",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
        return response.json()

    async def get_authenticated_user(self, *, access_token: str) -> dict[str, Any]:
        return await self._get_json(access_token=access_token, path="/user")

    async def list_repositories(
        self, *, access_token: str, per_page: int = 50
    ) -> list[dict[str, Any]]:
        result = await self._get_json(
            access_token=access_token,
            path="/user/repos",
            params={"per_page": per_page, "sort": "updated", "affiliation": "owner,collaborator,organization_member"},
        )
        return list(result)

    async def get_repository(
        self, *, access_token: str, owner: str, name: str
    ) -> dict[str, Any]:
        return await self._get_json(access_token=access_token, path=f"/repos/{owner}/{name}")

    async def list_branches(
        self, *, access_token: str, owner: str, name: str
    ) -> list[dict[str, Any]]:
        result = await self._get_json(
            access_token=access_token,
            path=f"/repos/{owner}/{name}/branches",
            params={"per_page": 100},
        )
        return list(result)

    async def list_commits(
        self,
        *,
        access_token: str,
        owner: str,
        name: str,
        sha: str | None = None,
        per_page: int = 20,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"per_page": per_page}
        if sha:
            params["sha"] = sha
        result = await self._get_json(
            access_token=access_token,
            path=f"/repos/{owner}/{name}/commits",
            params=params,
        )
        return list(result)

    async def download_tarball(
        self,
        *,
        access_token: str,
        owner: str,
        name: str,
        ref: str,
        max_bytes: int,
    ) -> bytes:
        """Download a pinned-ref tar.gz archive via GitHub API without invoking git hooks."""
        url = f"{self._settings.github_api_base_url.rstrip('/')}/repos/{owner}/{name}/tarball/{ref}"
        async with self._client() as client:
            async with client.stream("GET", url, headers=self._headers(access_token)) as response:
                if response.status_code == 404:
                    raise AppError(
                        "Repository or commit reference not found.",
                        code="GITHUB_NOT_FOUND",
                        status_code=status.HTTP_404_NOT_FOUND,
                    )
                if response.status_code >= 400:
                    raise AppError(
                        f"GitHub tarball download failed (HTTP {response.status_code}).",
                        code="GITHUB_DOWNLOAD_FAILED",
                        status_code=status.HTTP_502_BAD_GATEWAY,
                    )
                buf = bytearray()
                async for chunk in response.aiter_bytes(65536):
                    buf.extend(chunk)
                    if len(buf) > max_bytes:
                        raise AppError(
                            f"Downloaded repository archive exceeds limit ({max_bytes} bytes).",
                            code="ARCHIVE_SIZE_LIMIT",
                            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                        )
                return bytes(buf)
