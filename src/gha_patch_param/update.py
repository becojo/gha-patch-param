from collections import defaultdict
from pydantic import BaseModel
from pathlib import Path
from ast_grep_py import SgNode, SgRoot, Edit
from .config import Config, ConfigAction
from .github import GithubClient
import logging

logger = logging.getLogger(__name__)


class Update:
    def __init__(self, path: Path, config: Config) -> None:
        self.path = path.resolve()
        self.workflows: list[Workflow] = []
        self.config = config
        self.actions_to_patch: set[str] = set()
        self.action_configs: dict[str, ConfigAction] = {}

        self._parse_workflows()

    def _parse_workflows(self) -> None:
        yaml_files = self.path.glob(".github/workflows/*.yaml")
        yml_files = self.path.glob(".github/workflows/*.yml")

        for file in list(yaml_files) + list(yml_files):
            workflow = Workflow.from_path(file)
            self.workflows.append(workflow)

    def get_actions_to_patch(self) -> dict[str, set[str]]:
        actions_paths: dict[str, set[str]] = defaultdict(set)
        config_actions = {ca.name.lower() for ca in self.config.actions}

        for workflow in self.workflows:
            for action_name, _ in workflow.actions.items():
                action_name = action_name.lower()
                if action_name in config_actions:
                    actions_paths[action_name].add(workflow.path)
        self.actions_to_patch = set(actions_paths.keys())
        return actions_paths

    def fetch_updates(self, github_client: GithubClient) -> None:
        repo_releases: dict[str, str] = {}
        for action in self.config.actions:
            if action.name.lower() not in self.actions_to_patch:
                continue

            if action.value.string is None and action.value.github_release is not None:
                repo_releases[action.value.github_release.lower()] = ""

        repo_releases = github_client.get_latest_release(list(repo_releases.keys()))

        for action in self.config.actions:
            if action.name.lower() not in self.actions_to_patch:
                continue

            action = action.model_copy()
            if action.value.string is not None:
                continue

            if action.value.github_release is not None:
                latest_version = repo_releases.get(action.value.github_release.lower())
                action.value.string = latest_version

            if (
                action.value.strip_prefix
                and action.value.string is not None
                and action.value.string.startswith(action.value.strip_prefix)
            ):
                action.value.string = action.value.string[
                    len(action.value.strip_prefix) :
                ]
            self.action_configs[action.name.lower()] = action

    def apply_edits(self) -> bool:
        edited = False
        for workflow in self.workflows:
            updates = []
            for action_name, nodes in workflow.actions.items():
                action_name_lower = action_name.lower()
                if action_name_lower not in self.action_configs:
                    continue
                action_config = self.action_configs[action_name_lower]

                for node in nodes:
                    match = node.find(
                        {
                            "rule": {
                                "all": [
                                    {"kind": "block_mapping_pair"},
                                    {
                                        "has": {
                                            "field": "key",
                                            "regex": f"\\b{action_config.param}\\b",
                                        }
                                    },
                                    {"has": {"field": "value", "pattern": "$VALUE"}},
                                ]
                            }
                        }
                    )
                    if not match:
                        continue

                    value_node = match.get_match("VALUE")
                    if not value_node:
                        continue

                    quote = _string_quote(value_node)
                    new_value = f"{quote}{action_config.value.string}{quote}"

                    if value_node.text() == new_value:
                        continue

                    updates.append(
                        f"{action_config.name} {action_config.param}: {value_node.text()} -> {new_value}"
                    )
                    workflow.edits.append(
                        value_node.replace(
                            f"{quote}{action_config.value.string}{quote}"
                        )
                    )
            if updates:
                logger.info(f"In workflow {workflow.path.relative_to(self.path)}:")
                for update in updates:
                    logger.info(f"  {update}")
                edited = True
        return edited

    def write_changes(self) -> None:
        for workflow in self.workflows:
            workflow.write_edits()


def _string_quote(node: SgNode | None) -> str:
    if not node or not node.child(0):
        return ""

    match node.child(0).kind():
        case "single_quote_scalar":
            return "'"
        case "double_quote_scalar":
            return '"'
    return ""

STEPS_QUERY = {
    "utils": {
        "uses": {
            "all": [
                {"kind": "block_mapping_pair"},
                {"has": {"field": "key", "regex": r"\buses\b"}},
                {"has": {"field": "value", "pattern": "$ACTION"}},
            ],
        },
        "with": {
            "all": [
                {"kind": "block_mapping_pair"},
                {"has": {"field": "key", "regex": r"\bwith\b"}},
            ],
        },
    },
    "rule": {
        "all": [
            {"kind": "block_mapping"},
            {"has": {"matches": "uses"}},
            {"has": {"matches": "with"}},
        ]
    },
}


class Workflow(BaseModel):
    path: Path
    node: SgNode | None = None
    actions: dict[str, list[SgNode]] = {}
    edits: list[Edit] = []

    class Config:
        arbitrary_types_allowed = True

    @classmethod
    def from_path(cls, path: Path) -> "Workflow":
        w = cls(path=path)
        w.parse()
        return w

    def parse(self) -> None:
        src = ""
        with open(self.path, "r") as f:
            src = f.read()
        root = SgRoot(src, "yaml")
        self.node = root.root()

        steps = self.node.find_all(pattern="steps: $$$")
        for step in steps:
            nodes = step.find_all(STEPS_QUERY)

            for node in nodes:
                # TODO: trim quotes?
                action = node.get_match("ACTION").text()
                if "@" not in action:
                    continue
                action = action.split("@")[0]
                action = action.lower()
                if action not in self.actions:
                    self.actions[action] = []
                self.actions[action].append(node)

    def write_edits(self) -> None:
        if not self.edits or not self.node:
            return

        new_src = self.node.commit_edits(self.edits)
        with open(self.path, "w") as f:
            f.write(new_src)
