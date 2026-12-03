"""Run the release decision step against real Git tags without contacting GitHub."""

import os
import subprocess
from pathlib import Path
from textwrap import dedent

import pytest

WORKFLOW = Path(__file__).resolve().parents[2] / ".github/workflows/release-due.yml"


@pytest.mark.parametrize(
    ("tag", "force", "due", "next_version"),
    [
        (None, "", "false", None),
        (None, "true", "false", None),
        ("docs", "true", "false", None),
        ("v1.2.3", "true", "true", "1.2.4"),
    ],
)
def test_release_decision_requires_a_reachable_version_tag(tmp_path, tag, force, due, next_version):
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(
        [
            "git", "-c", "user.name=Release Check", "-c", "user.email=release@example.test",
            "-c", "commit.gpgsign=false", "commit", "-qm", "Baseline", "--allow-empty",
        ],
        cwd=repo,
        check=True,
    )
    if tag is not None:
        subprocess.run(["git", "tag", tag], cwd=repo, check=True)

    gh = tmp_path / "gh"
    gh.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    gh.chmod(0o755)
    output = tmp_path / "github-output"

    workflow = WORKFLOW.read_text(encoding="utf-8")
    block = workflow.split("        id: due\n        run: |\n", 1)[1]
    script = dedent(block.split("\n      - name:", 1)[0])
    subprocess.run(
        ["bash", "-e", "-c", script],
        cwd=repo,
        env={
            **os.environ,
            "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
            "FORCE": force,
            "GITHUB_OUTPUT": str(output),
        },
        check=True,
    )

    outputs = dict(line.split("=", 1) for line in output.read_text(encoding="utf-8").splitlines())
    assert outputs["due"] == due
    assert outputs.get("next") == next_version
