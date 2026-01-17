import requests
from pydantic import BaseModel, Field
import os
import logging

logger = logging.getLogger(__name__)
USER_AGENT = "gha_patch_param.github.GithubClient"


class GithubClient(BaseModel):
    token: str = os.getenv("GITHUB_TOKEN", "")
    base_url: str = os.getenv("GITHUB_API_URL", "https://api.github.com")
    cache: dict[str, str] = Field(default_factory=dict)

    def get_latest_release(self, repos: list[str]) -> dict[str, str]:
        results = {}
        repos_to_fetch = []
        headers = {"User-Agent": USER_AGENT}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        for repo in repos:
            if repo in self.cache:
                results[repo] = self.cache[repo]
                continue
            repos_to_fetch.append(repo)

        if not repos_to_fetch:
            return results

        response = requests.post(
            f"{self.base_url}/graphql",
            json={"query": _release_graphql_query(repos_to_fetch)},
            headers=headers,
        )
        response.raise_for_status()

        data = response.json().get("data", {})
        for i, repo in enumerate(repos_to_fetch):
            repo_data = data.get(f"r{i}", {})
            latest_release = repo_data.get("latestRelease", {})
            tag_name = latest_release.get("tagName", "")
            results[repo] = tag_name
            self.cache[repo] = tag_name

        return results


def _release_graphql_query(repos: list[str]) -> str:
    parts = ["fragment F on Repository { latestRelease { tagName } }", "query {"]
    for i, repo in enumerate(repos):
        owner, name = repo.split("/")
        repo_query = (
            f"""r{i}: repository(owner: "{owner}", name: "{name}") {{ ...F }}"""
        )
        parts.append(repo_query)
    parts.append("}")
    return "".join(parts)
