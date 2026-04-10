from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .models.schemas import SystemConfig


EXPECTED_NODE_CLASSES = {
    "prompt_node_id": "CLIPTextEncode",
    "ksampler_node_id": "KSampler",
    "latent_node_id": "EmptySD3LatentImage",
    "save_node_id": "SaveImage",
}

EXPECTED_NODE_FIELDS = {
    "prompt_node_id": ["text"],
    "ksampler_node_id": ["seed", "steps"],
    "latent_node_id": ["width", "height", "batch_size"],
    "save_node_id": ["filename_prefix"],
}


def model_dump(model: Any) -> dict[str, Any]:
    if hasattr(model, "model_dump"):
        return model.model_dump()
    return model.dict()


class ConfigManager:
    def __init__(self) -> None:
        self.root_dir = Path(__file__).resolve().parents[2]
        self.config_path = self.root_dir / "config.json"
        self._config: SystemConfig | None = None
        self._workflow_template: dict[str, Any] | None = None

    @property
    def config(self) -> SystemConfig:
        if self._config is None:
            self.load_config()
        assert self._config is not None
        return self._config

    def resolve_path(self, raw_path: str) -> Path:
        path = Path(raw_path)
        if not path.is_absolute():
            path = (self.root_dir / path).resolve()
        return path

    def _write_json(self, path: Path, data: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def _ensure_default_config(self) -> None:
        if self.config_path.exists():
            return
        default_config = SystemConfig()
        self._write_json(self.config_path, model_dump(default_config))

    def ensure_runtime_dirs(self, config: SystemConfig) -> None:
        self.resolve_path(config.output_dir).mkdir(parents=True, exist_ok=True)
        self.resolve_path(config.temp_dir).mkdir(parents=True, exist_ok=True)
        self.resolve_path(config.job_store).parent.mkdir(parents=True, exist_ok=True)

    def validate_url(self, value: str) -> None:
        parsed = urlparse(value)
        if not parsed.scheme or not parsed.netloc:
            raise ValueError("ComfyUI 地址不是合法 URL。")

    def load_workflow_template(self, config: SystemConfig | None = None) -> dict[str, Any]:
        active_config = config or self.config
        workflow_path = self.resolve_path(active_config.workflow_path)
        if not workflow_path.exists():
            raise ValueError(f"工作流文件不存在：{workflow_path}")
        try:
            workflow = json.loads(workflow_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError("工作流 JSON 格式错误。") from exc
        if not isinstance(workflow, dict):
            raise ValueError("工作流 JSON 顶层必须是对象。")
        return workflow

    def validate_workflow(self, workflow: dict[str, Any], config: SystemConfig | None = None) -> None:
        active_config = config or self.config
        node_mapping = model_dump(active_config.node_mapping)
        for key, node_id in node_mapping.items():
            node = workflow.get(node_id)
            if node is None:
                raise ValueError(f"工作流缺少节点：{key} -> {node_id}")
            expected_class = EXPECTED_NODE_CLASSES[key]
            actual_class = node.get("class_type")
            if actual_class != expected_class:
                raise ValueError(f"节点 {node_id} 类型错误，期望 {expected_class}，实际 {actual_class}")
            inputs = node.get("inputs", {})
            for field_name in EXPECTED_NODE_FIELDS[key]:
                if field_name not in inputs:
                    raise ValueError(f"节点 {node_id} 缺少输入字段 inputs.{field_name}")

    def validate_config(self, config: SystemConfig) -> None:
        self.validate_url(config.comfyui_base_url)
        self.ensure_runtime_dirs(config)
        workflow = self.load_workflow_template(config)
        self.validate_workflow(workflow, config)

    def load_config(self) -> SystemConfig:
        self._ensure_default_config()
        try:
            raw = json.loads(self.config_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError("config.json 格式错误。") from exc
        config = SystemConfig(**raw)
        self.validate_config(config)
        self._config = config
        self._workflow_template = self.load_workflow_template(config)
        return config

    def save_config(self, config: SystemConfig) -> SystemConfig:
        self.validate_config(config)
        self._write_json(self.config_path, model_dump(config))
        self._config = config
        self._workflow_template = self.load_workflow_template(config)
        return config

    def get_workflow_template(self) -> dict[str, Any]:
        if self._workflow_template is None:
            self._workflow_template = self.load_workflow_template()
        return self._workflow_template

