from __future__ import annotations

import json
import ssl
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from uuid import uuid4

from src.core.config import settings


DEFAULT_GIGACHAT_AUTH_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
DEFAULT_GIGACHAT_BASE_URL = "https://gigachat.devices.sberbank.ru/api/v1"
DEFAULT_GIGACHAT_MODEL = "GigaChat"
DEFAULT_GIGACHAT_SCOPE = "GIGACHAT_API_PERS"
DEFAULT_SYSTEM_PROMPT = (
    "You are an aviation maintenance assistant for a decision-support system. "
    "Answer in Russian. Use only the provided context and do not invent facts, "
    "numbers, dates, identifiers, or regulatory requirements. Clearly separate "
    "facts from cautious inferences. Recommendations are advisory and must not "
    "be presented as final airworthiness or dispatch decisions. If data is "
    "missing or inconsistent, say so explicitly."
)


class GigaChatConfigurationError(RuntimeError):
    """Raised when GigaChat credentials are not configured."""


class GigaChatAPIError(RuntimeError):
    """Raised when GigaChat API returns an unexpected response."""


@dataclass
class GigaChatClient:
    api_key: str | None = settings.gigachat_api_key
    model: str = settings.gigachat_model or DEFAULT_GIGACHAT_MODEL
    scope: str = settings.gigachat_scope or DEFAULT_GIGACHAT_SCOPE
    auth_url: str = settings.gigachat_auth_url or DEFAULT_GIGACHAT_AUTH_URL
    base_url: str = settings.gigachat_base_url or DEFAULT_GIGACHAT_BASE_URL
    timeout_seconds: int = settings.gigachat_timeout_seconds
    verify_ssl: bool = settings.gigachat_verify_ssl

    _access_token: str | None = None
    _access_token_expires_at: float = 0.0

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def explain(self, prompt: str) -> str:
        token = self._get_access_token()
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": DEFAULT_SYSTEM_PROMPT,
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        }
        response = self._request_json(
            url=f"{self.base_url.rstrip('/')}/chat/completions",
            method="POST",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            body=json.dumps(payload).encode("utf-8"),
        )

        try:
            return response["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise GigaChatAPIError("Unexpected GigaChat chat response format") from exc

    def _get_access_token(self) -> str:
        if not self.api_key:
            raise GigaChatConfigurationError("GigaChat API key is not configured")

        now = time.time()
        if self._access_token and now < self._access_token_expires_at:
            return self._access_token

        body = urllib.parse.urlencode({"scope": self.scope}).encode("utf-8")
        response = self._request_json(
            url=self.auth_url,
            method="POST",
            headers={
                "Authorization": f"Basic {self.api_key}",
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept": "application/json",
                "RqUID": str(uuid4()),
            },
            body=body,
        )

        token = response.get("access_token")
        if not token:
            raise GigaChatAPIError("GigaChat auth response does not contain access_token")

        expires_at = response.get("expires_at")
        if isinstance(expires_at, int | float):
            self._access_token_expires_at = expires_at / 1000 - 60
        else:
            self._access_token_expires_at = now + 25 * 60

        self._access_token = token
        return token

    def _request_json(
        self,
        url: str,
        method: str,
        headers: dict[str, str],
        body: bytes,
    ) -> dict:
        request = urllib.request.Request(url=url, method=method, headers=headers, data=body)
        context = None if self.verify_ssl else ssl._create_unverified_context()
        handlers = [urllib.request.ProxyHandler({})]
        if context is not None:
            handlers.append(urllib.request.HTTPSHandler(context=context))
        opener = urllib.request.build_opener(*handlers)

        try:
            with opener.open(request, timeout=self.timeout_seconds) as response:
                response_body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace")
            raise GigaChatAPIError(f"GigaChat HTTP error {exc.code}: {error_body}") from exc
        except urllib.error.URLError as exc:
            raise GigaChatAPIError(f"GigaChat request failed: {exc.reason}") from exc

        try:
            return json.loads(response_body)
        except json.JSONDecodeError as exc:
            raise GigaChatAPIError("GigaChat response is not valid JSON") from exc


gigachat_client = GigaChatClient()
