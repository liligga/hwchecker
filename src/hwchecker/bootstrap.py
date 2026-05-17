import punq

from hwchecker.application.app import Application
from hwchecker.application.ports import AssignmentRepository, PromptRepository
from hwchecker.application.use_cases import (
    GeneratePromptsUseCase,
    ProcessAssignmentsUseCase,
    clean_data,
    count_stats,
    generate_report,
    run_browser,
    run_downloader,
    run_parallel,
)
from hwchecker.infrastructure.storage import (
    FilesystemAssignmentRepository,
    FilesystemPromptRepository,
)


def build_container() -> punq.Container:
    container = punq.Container()

    container.register("run_browser", instance=run_browser)
    container.register("run_downloader", instance=run_downloader)
    container.register("count_stats", instance=count_stats)
    container.register("run_parallel", instance=run_parallel)
    container.register("clean_data", instance=clean_data)
    container.register("generate_report", instance=generate_report)
    container.register(AssignmentRepository, instance=FilesystemAssignmentRepository())
    container.register(PromptRepository, instance=FilesystemPromptRepository())
    container.register(
        ProcessAssignmentsUseCase,
        instance=ProcessAssignmentsUseCase(container.resolve(AssignmentRepository)),
    )
    container.register(
        GeneratePromptsUseCase,
        instance=GeneratePromptsUseCase(
            container.resolve(AssignmentRepository),
            container.resolve(PromptRepository),
        ),
    )

    container.register(
        Application,
        instance=Application(
            run_browser=container.resolve("run_browser"),
            run_downloader=container.resolve("run_downloader"),
            process_assignments=container.resolve(ProcessAssignmentsUseCase),
            generate_all_prompts=container.resolve(GeneratePromptsUseCase),
            count_stats=container.resolve("count_stats"),
            run_parallel=container.resolve("run_parallel"),
            clean_data=container.resolve("clean_data"),
            generate_report=container.resolve("generate_report"),
            assignment_repository=container.resolve(AssignmentRepository),
        ),
    )

    return container


def create_application() -> Application:
    return build_container().resolve(Application)
