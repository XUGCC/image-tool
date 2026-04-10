from backend.app.config import ConfigManager
from backend.app.models.schemas import GenerationSettings
from backend.app.services.job_service import aggregate_item_status, aggregate_job_status, resolve_seed
from backend.app.services.workflow_service import WorkflowService


def test_workflow_service_replaces_runtime_fields() -> None:
    config_manager = ConfigManager()
    config_manager.load_config()
    service = WorkflowService(config_manager)
    settings = GenerationSettings(width=768, height=1024, steps=12, output_format="png")

    workflow = service.build_workflow(
        assembled_prompt="白瓷浅碗中的蒸梨，无文字",
        settings=settings,
        seed=123456,
        filename_prefix="batch/job_x/item_1",
    )

    assert workflow["57:27"]["inputs"]["text"] == "白瓷浅碗中的蒸梨，无文字"
    assert workflow["57:3"]["inputs"]["seed"] == 123456
    assert workflow["57:3"]["inputs"]["steps"] == 12
    assert workflow["57:13"]["inputs"]["width"] == 768
    assert workflow["57:13"]["inputs"]["height"] == 1024
    assert workflow["57:13"]["inputs"]["batch_size"] == 1
    assert workflow["9"]["inputs"]["filename_prefix"] == "batch/job_x/item_1"


def test_seed_resolution_and_status_aggregation() -> None:
    incremental = GenerationSettings(seed_mode="incremental", base_seed=1000)
    fixed = GenerationSettings(seed_mode="fixed", base_seed=99)

    assert resolve_seed(incremental, 1) == 1000
    assert resolve_seed(incremental, 3) == 1002
    assert resolve_seed(fixed, 4) == 99

    assert aggregate_item_status(["completed", "completed"]) == "completed"
    assert aggregate_item_status(["failed", "failed"]) == "failed"
    assert aggregate_item_status(["completed", "failed"]) == "partial_success"
    assert aggregate_job_status(["completed", "failed"], False) == "partial_success"
    assert aggregate_job_status(["failed", "failed"], False) == "failed"
    assert aggregate_job_status(["completed", "completed"], False) == "completed"
    assert aggregate_job_status(["completed", "cancelled"], True) == "cancelled"
