from collections.abc import Callable
from dataclasses import dataclass

from hwchecker.application.ports import AssignmentRepository


@dataclass(frozen=True)
class Application:
    run_browser: Callable[..., None]
    run_downloader: Callable[..., None]
    process_assignments: Callable[..., None]
    generate_all_prompts: Callable[..., None]
    count_stats: Callable[..., None]
    run_parallel: Callable[..., None]
    clean_data: Callable[..., None]
    generate_report: Callable[..., None]
    assignment_repository: AssignmentRepository
