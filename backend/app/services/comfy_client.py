from __future__ import annotations

import asyncio
from typing import Any

import httpx


class ComfyUIClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(base_url=self.base_url, timeout=30.0)

    async def close(self) -> None:
        await self._client.aclose()

    async def check_reachable(self) -> tuple[bool, str]:
        try:
            response = await self._client.get("/")
            if response.status_code < 500:
                return True, "ComfyUI 可访问。"
            return False, f"ComfyUI 返回异常状态码：{response.status_code}"
        except httpx.HTTPError as exc:
            return False, f"无法连接 ComfyUI：{exc}"

    async def submit_prompt(self, workflow: dict[str, Any]) -> str:
        try:
            response = await self._client.post("/prompt", json={"prompt": workflow})
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise RuntimeError(f"提交 ComfyUI prompt 失败：{exc}") from exc

        data = response.json()
        prompt_id = data.get("prompt_id")
        if not prompt_id:
            raise RuntimeError("ComfyUI 未返回 prompt_id。")
        return str(prompt_id)

    async def wait_for_history(
        self,
        prompt_id: str,
        *,
        timeout_seconds: int = 600,
        poll_interval: float = 2.0,
    ) -> dict[str, Any]:
        deadline = asyncio.get_running_loop().time() + timeout_seconds
        while True:
            try:
                response = await self._client.get(f"/history/{prompt_id}")
                response.raise_for_status()
            except httpx.HTTPError as exc:
                raise RuntimeError(f"查询 ComfyUI history 失败：{exc}") from exc

            payload = response.json()
            if isinstance(payload, dict):
                if prompt_id in payload:
                    return payload[prompt_id]
                if payload.get("outputs"):
                    return payload

            if asyncio.get_running_loop().time() >= deadline:
                raise TimeoutError("等待 ComfyUI history 超时。")
            await asyncio.sleep(poll_interval)

    def extract_images(self, history_entry: dict[str, Any]) -> list[dict[str, Any]]:
        outputs = history_entry.get("outputs", {})
        result: list[dict[str, Any]] = []
        for node_output in outputs.values():
            for image in node_output.get("images", []):
                if image.get("filename"):
                    result.append(image)
        return result

    async def download_image(self, image_ref: dict[str, Any]) -> bytes:
        params = {
            "filename": image_ref.get("filename"),
            "subfolder": image_ref.get("subfolder", ""),
            "type": image_ref.get("type", "output"),
        }
        try:
            response = await self._client.get("/view", params=params)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise RuntimeError(f"下载 ComfyUI 图片失败：{exc}") from exc
        return response.content

    async def interrupt(self) -> None:
        try:
            response = await self._client.post("/interrupt")
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise RuntimeError(f"中断 ComfyUI 当前执行失败：{exc}") from exc

    async def clear_queue(self) -> None:
        try:
            response = await self._client.post("/queue", json={"clear": True})
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise RuntimeError(f"清空 ComfyUI 队列失败：{exc}") from exc
