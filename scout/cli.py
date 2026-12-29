"""CLI interface — accepts a profile YAML and runs the full pipeline."""

from __future__ import annotations

from pathlib import Path

import click
import yaml

from scout.models import StudentProfile
from scout.orchestrator import Orchestrator


@click.command()
@click.argument("profile_path", type=click.Path(exists=True, path_type=Path))
@click.option(
    "-o", "--output",
    type=click.Path(path_type=Path),
    default=None,
    help="Output path for the Markdown report. Defaults to ./report.md",
)
def main(profile_path: Path, output: Path | None) -> None:
    """Scout — find scholarships and internships matching your profile.

    PROFILE_PATH is a YAML file with your student profile.
    See examples/profile.yaml for the format.
    """
    # Load profile
    with open(profile_path) as f:
        data = yaml.safe_load(f)

    try:
        profile = StudentProfile(**data)
    except Exception as e:
        raise click.ClickException(f"Invalid profile YAML: {e}")

    click.echo(f"🔍 Scout starting for {profile.name}")
    click.echo(f"   Major: {profile.major} | GPA: {profile.gpa} | Year: {profile.year}")
    click.echo()

    # Run pipeline
    orchestrator = Orchestrator()
    output_path = output or Path("report.md")
    report = orchestrator.run(profile, output_path=str(output_path))

    click.echo()
    click.echo(f"✅ Done! Report saved to {output_path}")


if __name__ == "__main__":
    main()