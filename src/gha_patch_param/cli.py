import logging
import argparse
from pathlib import Path

from .update import Update
from .configs.version_update import config
from .github import GithubClient

logger = logging.getLogger(__name__)
yes_all = False

def confirm(prompt: str) -> bool:
    if yes_all:
        logger.info(f"{prompt} -- yes")
        return True
    return input(f"\n{prompt} (y/N): ").lower() == "y"

def update(path: Path) -> None:
    cmd = Update(path=path.resolve(), config=config)
    actions_to_patch = cmd.get_actions_to_patch()

    if not actions_to_patch:
        logger.info("No actions to patch found.")
        return

    logger.info("Actions to be patched:")
    for action, paths in actions_to_patch.items():
        logger.info(f"{action} in workflows:")
        for p in paths:
            logger.info(f"  {p.relative_to(cmd.path)}")

    if not confirm("Proceed to fetch latest values?"):
        logger.info("Aborting update.")
        return

    cmd.fetch_updates(github_client=GithubClient())
    edited = cmd.apply_edits()
    if not edited:
        logger.info("No changes to apply.")
        return

    if not confirm("Do you want to write the above changes?"):
        logger.info("Aborting write.")
        return

    cmd.write_changes()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    parser = argparse.ArgumentParser(prog="gha-patch-param")
    subparsers = parser.add_subparsers(dest="command", required=True)

    update_parser = subparsers.add_parser("update", help="Update a folder")
    update_parser.add_argument("path", type=Path, help="Path to the folder")
    update_parser.add_argument("-y", "--yes", action="store_true", help="Automatic yes to prompts")

    args = parser.parse_args()
    global yes_all
    yes_all = args.yes

    match args.command:
        case "update":
            update(args.path)
