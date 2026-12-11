"""Client for communicating with the remote/local Ollama instance."""
import json
import time
import requests
from typing import Dict, Any, Optional
from config.settings import settings
from warehouse.usage_repository import usage_repo

class OllamaClient:
    def __init__(self, host: Optional[str] = None):
        self.host = (host or settings.OLLAMA_HOST).rstrip("/")

    @staticmethod
    def _record_usage(
        data: Dict[str, Any],
        task_name: str,
        target: str,
        model: str,
        elapsed_ms: float,
        prompt: str,
        status: str = "success",
        error_message: str = ""
    ) -> None:
        """Safely logs Ollama token & latency metrics without interrupting generation."""
        try:
            prompt_tokens = int(data.get("prompt_eval_count") or 0)
            completion_tokens = int(data.get("eval_count") or 0)
            dur_ns = data.get("total_duration")
            duration_ms = (float(dur_ns) / 1_000_000.0) if dur_ns else elapsed_ms
            usage_repo.log_llm_usage(
                task_name=task_name,
                model=data.get("model") or model,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                duration_ms=duration_ms,
                brand_or_target=target,
                status=status,
                error_message=error_message,
                prompt_preview=prompt.replace("\n", " ")[:180]
            )
        except Exception:
            pass

    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        model: Optional[str] = None,
        json_format: bool = False,
        timeout: Optional[int] = None,
        task_name: str = "general_generation",
        target: str = ""
    ) -> str:
        """Sends a completion request to Ollama with optional JSON mode and logs token usage."""
        selected_model = model or settings.DEFAULT_TEXT_MODEL
        url = f"{self.host}/api/generate"
        payload: Dict[str, Any] = {
            "model": selected_model,
            "prompt": prompt,
            "stream": False
        }
        if system:
            payload["system"] = system
        if json_format:
            payload["format"] = "json"

        req_timeout = timeout or settings.OLLAMA_TIMEOUT
        t0 = time.perf_counter()
        try:
            resp = requests.post(url, json=payload, timeout=req_timeout)
            resp.raise_for_status()
            data = resp.json()
            self._record_usage(data, task_name, target, selected_model, (time.perf_counter() - t0) * 1000, prompt, "success")
            return data.get("response", "").strip()
        except requests.exceptions.RequestException as e:
            if selected_model != settings.FAST_TEXT_MODEL:
                print(f"[Ollama] Primary model '{selected_model}' failed: {e}. Trying fallback '{settings.FAST_TEXT_MODEL}'...")
                payload["model"] = settings.FAST_TEXT_MODEL
                t1 = time.perf_counter()
                try:
                    resp = requests.post(url, json=payload, timeout=60)
                    resp.raise_for_status()
                    data = resp.json()
                    self._record_usage(data, task_name, target, settings.FAST_TEXT_MODEL, (time.perf_counter() - t1) * 1000, prompt, "fallback_success")
                    return data.get("response", "").strip()
                except Exception as fb_err:
                    self._record_usage({}, task_name, target, settings.FAST_TEXT_MODEL, (time.perf_counter() - t1) * 1000, prompt, "error", str(fb_err))
                    raise RuntimeError(f"Ollama fallback request failed: {fb_err}")
            self._record_usage({}, task_name, target, selected_model, (time.perf_counter() - t0) * 1000, prompt, "error", str(e))
            raise RuntimeError(f"Ollama request failed: {e}")

    def generate_json(
        self,
        prompt: str,
        system: Optional[str] = None,
        model: Optional[str] = None,
        task_name: str = "general_json",
        target: str = ""
    ) -> Dict[str, Any]:
        """Generates structured JSON output from Ollama."""
        raw = self.generate(prompt, system=system, model=model, json_format=True, task_name=task_name, target=target)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            # Basic JSON extractor if text precedes/follows JSON
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start != -1 and end != 0:
                return json.loads(raw[start:end])
            raise ValueError(f"Could not parse valid JSON from LLM: {raw}")

ollama = OllamaClient()

