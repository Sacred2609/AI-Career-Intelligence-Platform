from abc import ABC, abstractmethod
from urllib.parse import urlencode
from app.core.config import get_settings

settings = get_settings()


class GitHubIntegrationInterface(ABC):
    """Interface for future GitHub repository intelligence (Phase 2+)."""

    @abstractmethod
    def get_oauth_authorize_url(self, state: str) -> str:
        pass


class GitHubIntegrationHook(GitHubIntegrationInterface):
    """Phase 1 hook: OAuth URL generation with minimal public-only scope."""

    DEFAULT_SCOPE = "read:user public_repo"

    def get_oauth_authorize_url(self, state: str) -> str:
        params = urlencode(
            {
                "client_id": settings.GITHUB_CLIENT_ID,
                "redirect_uri": settings.GITHUB_REDIRECT_URI,
                "scope": self.DEFAULT_SCOPE,
                "state": state,
            }
        )
        return f"https://github.com/login/oauth/authorize?{params}"
