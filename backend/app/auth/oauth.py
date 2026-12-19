from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class OAuthIdentity:
    provider: str
    provider_user_id: str
    email: str
    name: str | None = None


class OAuthProvider(Protocol):
    name: str

    def authorization_url(self, state: str) -> str: ...

    def identity_from_callback(self, code: str) -> OAuthIdentity: ...


class OAuthRegistry:
    """Provider registry used later by Google, GitHub and Yandex adapters."""

    def __init__(self) -> None:
        self._providers: dict[str, OAuthProvider] = {}

    def register(self, provider: OAuthProvider) -> None:
        self._providers[provider.name] = provider

    def get(self, name: str) -> OAuthProvider:
        try:
            return self._providers[name]
        except KeyError as error:
            raise ValueError(f"Unknown OAuth provider: {name}") from error
