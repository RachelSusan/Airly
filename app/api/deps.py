"""Shared request dependencies: services, AI client and rate limits."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import cast

from fastapi import Request

from app.ai.client import GeminiClient
from app.api.errors import AppError
from app.config import Settings
from app.security.client_ip import client_ip
from app.security.rate_limit import SlidingWindowLimiter
from app.services.air_grid import AirGridService
from app.services.air_history import AirHistoryService
from app.services.air_quality import AirQualityService
from app.services.geocoding import GeocodingService

RATE_LIMITS: dict[str, int] = {"read": 60, "ai": 10, "chat": 20}  # requests per minute


def get_settings_dep(request: Request) -> Settings:
    """App settings."""
    return cast("Settings", request.app.state.settings)


def get_air_service(request: Request) -> AirQualityService:
    """Shared air-quality service."""
    return cast("AirQualityService", request.app.state.air_service)


def get_geocoding_service(request: Request) -> GeocodingService:
    """Shared geocoding service."""
    return cast("GeocodingService", request.app.state.geocoding_service)


def get_grid_service(request: Request) -> AirGridService:
    """Shared air-grid service."""
    return cast("AirGridService", request.app.state.grid_service)


def get_history_service(request: Request) -> AirHistoryService:
    """Shared air-history service."""
    return cast("AirHistoryService", request.app.state.history_service)


def get_ai(request: Request) -> GeminiClient | None:
    """Gemini client, or ``None`` when AI is not configured."""
    return cast("GeminiClient | None", request.app.state.ai)


def build_limiters() -> dict[str, SlidingWindowLimiter]:
    """One limiter per endpoint group."""
    return {group: SlidingWindowLimiter(limit) for group, limit in RATE_LIMITS.items()}


def rate_limit(group: str) -> Callable[[Request], Awaitable[None]]:
    """Dependency that enforces the per-IP limit for ``group``."""

    async def _check(request: Request) -> None:
        settings = request.app.state.settings
        if not settings.rate_limit_enabled:
            return
        client = client_ip(
            request.client.host if request.client else None,
            ",".join(request.headers.getlist("x-forwarded-for")),
            trust_proxy=settings.trust_proxy_headers,
        )
        retry_after = request.app.state.limiters[group].hit(client)
        if retry_after is not None:
            raise AppError(
                429,
                "rate_limited",
                "Too many requests. Please wait a moment and try again.",
                headers={"Retry-After": str(retry_after)},
            )

    return _check
