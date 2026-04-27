"""Project configuration loading."""

from __future__ import annotations

import collections
import collections.abc
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

if not hasattr(collections, "Hashable"):
    collections.Hashable = collections.abc.Hashable


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle) or {}
    if not isinstance(payload, dict):
        raise ValueError(f"Config file {path} must contain a mapping.")
    return payload


@dataclass(frozen=True)
class ProjectConfig:
    repo_root: Path
    environment_name: str
    environment: dict[str, Any]
    providers: dict[str, dict[str, Any]]
    methodology: dict[str, Any]

    @property
    def default_as_of_date(self) -> str:
        return str(self.environment.get("default_as_of_date", "2024-09-10"))

    @property
    def artifacts_root(self) -> Path:
        return self.resolve_path(self.environment["artifacts_dir"])

    @property
    def reference_path(self) -> Path:
        return self.resolve_path(self.environment["references_path"])

    def resolve_path(self, value: str | Path) -> Path:
        path = Path(value)
        if path.is_absolute():
            return path
        return (self.repo_root / path).resolve()

    def provider(self, provider_name: str) -> dict[str, Any]:
        if provider_name not in self.providers:
            raise KeyError(f"Unknown provider config: {provider_name}")
        resolved = dict(self.providers[provider_name])
        for key in ("file_drop_path", "api_fixture_path"):
            raw_value = resolved.get(key)
            if raw_value:
                resolved[key] = str(self.resolve_path(raw_value))
        return resolved


def load_project_config(
    repo_root: str | Path,
    environment_name: str = "local",
) -> ProjectConfig:
    root = Path(repo_root).resolve()
    environment = _load_yaml(root / "config" / "environments" / f"{environment_name}.yaml")
    providers_payload = _load_yaml(root / "config" / "providers.yaml")
    methodology = _load_yaml(root / "config" / "methodology.yaml")

    providers = providers_payload.get("providers", {})
    if not isinstance(providers, dict):
        raise ValueError("config/providers.yaml must expose a 'providers' mapping.")

    return ProjectConfig(
        repo_root=root,
        environment_name=environment_name,
        environment=environment,
        providers=providers,
        methodology=methodology,
    )
