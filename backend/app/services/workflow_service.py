from __future__ import annotations

from copy import deepcopy
from typing import Any

from ..config import ConfigManager, model_dump
from ..models.schemas import GenerationSettings


class WorkflowService:
    def __init__(self, config_manager: ConfigManager) -> None:
        self.config_manager = config_manager

    def build_workflow(
        self,
        assembled_prompt: str,
        settings: GenerationSettings,
        seed: int,
        filename_prefix: str,
    ) -> dict[str, Any]:
        workflow = deepcopy(self.config_manager.get_workflow_template())
        config = self.config_manager.config
        node_mapping = model_dump(config.node_mapping)

        prompt_node_id = node_mapping["prompt_node_id"]
        ksampler_node_id = node_mapping["ksampler_node_id"]
        latent_node_id = node_mapping["latent_node_id"]
        save_node_id = node_mapping["save_node_id"]

        workflow[prompt_node_id]["inputs"]["text"] = assembled_prompt
        workflow[ksampler_node_id]["inputs"]["seed"] = seed
        workflow[ksampler_node_id]["inputs"]["steps"] = settings.steps
        workflow[latent_node_id]["inputs"]["width"] = settings.width
        workflow[latent_node_id]["inputs"]["height"] = settings.height
        workflow[latent_node_id]["inputs"]["batch_size"] = 1
        workflow[save_node_id]["inputs"]["filename_prefix"] = filename_prefix
        return workflow

