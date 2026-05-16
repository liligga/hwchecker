import punq

from hwchecker.application.app import Application
from hwchecker.application.use_cases import (
    clean_data,
    count_stats,
    generate_all_prompts,
    generate_report,
    process_assignments,
    run_browser,
    run_downloader,
    run_parallel,
)
from hwchecker.utils import get_available_assignments, get_students_for_assignment


def build_container() -> punq.Container:
    container = punq.Container()

    container.register("run_browser", instance=run_browser)
    container.register("run_downloader", instance=run_downloader)
    container.register("process_assignments", instance=process_assignments)
    container.register("generate_all_prompts", instance=generate_all_prompts)
    container.register("count_stats", instance=count_stats)
    container.register("run_parallel", instance=run_parallel)
    container.register("clean_data", instance=clean_data)
    container.register("generate_report", instance=generate_report)
    container.register("get_available_assignments", instance=get_available_assignments)
    container.register("get_students_for_assignment", instance=get_students_for_assignment)

    container.register(
        Application,
        instance=Application(
            run_browser=container.resolve("run_browser"),
            run_downloader=container.resolve("run_downloader"),
            process_assignments=container.resolve("process_assignments"),
            generate_all_prompts=container.resolve("generate_all_prompts"),
            count_stats=container.resolve("count_stats"),
            run_parallel=container.resolve("run_parallel"),
            clean_data=container.resolve("clean_data"),
            generate_report=container.resolve("generate_report"),
            get_available_assignments=container.resolve("get_available_assignments"),
            get_students_for_assignment=container.resolve("get_students_for_assignment"),
        ),
    )

    return container


def create_application() -> Application:
    return build_container().resolve(Application)
