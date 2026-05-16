from collections.abc import Callable
from dataclasses import dataclass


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
    get_available_assignments: Callable[..., list[int]]
    get_students_for_assignment: Callable[..., list[str]]
