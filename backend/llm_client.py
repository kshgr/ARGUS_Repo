import json
import os
import re
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
import random
from openai import RateLimitError

Json = Dict[str, Any]


# -------------------------
# Helpers: JSON extraction
# -------------------------


def extract_json_object(text: str) -> Dict[str, Any]:
    """
    Extract the first JSON object from a model output string.

    Robust to:
    - leading/trailing commentary
    - fenced code blocks ```json ... ```
    - extra text after the JSON object
    """
    if text is None or not str(text).strip():
        raise ValueError("Empty model output (expected JSON).")

    s = str(text).strip()

    # Remove fenced code blocks if present
    # e.g. ```json { ... } ``` or ``` { ... } ```
    if "```" in s:
        parts = s.split("```")
        # pick the largest chunk that contains a '{'
        candidate_chunks = [p for p in parts if "{" in p]
        if candidate_chunks:
            s = max(candidate_chunks, key=len).strip()
            # sometimes starts with "json\n{...}"
            if s.lower().startswith("json"):
                s = s[4:].lstrip()

    # Find first object start
    start = s.find("{")
    if start == -1:
        raise ValueError("No JSON object start '{' found in model output.")

    s2 = s[start:].lstrip()

    decoder = json.JSONDecoder()
    try:
        obj, end = decoder.raw_decode(s2)
    except json.JSONDecodeError as e:
        # Helpful debug context
        snippet = s2[:800]
        raise ValueError(f"Could not decode JSON object. Error={e}. Snippet={snippet!r}") from e

    if not isinstance(obj, dict):
        raise ValueError(f"Expected top-level JSON object, got {type(obj).__name__}.")

    # If you want: detect trailing non-whitespace and log it (not fail)
    trailing = s2[end:].strip()
    if trailing:
        # Keep this as debug; do NOT fail unless you want strictness
        # print(f"[warn] Trailing non-JSON content after first object ({len(trailing)} chars).")
        pass

    return obj

_RETRY_AFTER_RE = re.compile(r"Please try again in ([0-9.]+)(ms|s)", re.IGNORECASE)

def _extract_retry_after_seconds(msg: str) -> float | None:
    if not msg:
        return None
    m = _RETRY_AFTER_RE.search(msg)
    if not m:
        return None
    value = float(m.group(1))
    unit = m.group(2).lower()
    if unit == "ms":
        return value / 1000.0
    return value


def _retry_openai_call(fn, max_retries=6, base_sleep=1.0):
    """
    Wraps OpenAI calls with retry logic for:
    - 429 rate limits
    - transient network errors
    """
    for attempt in range(max_retries + 1):
        try:
            return fn()

        except RateLimitError as e:
            if attempt >= max_retries:
                raise

            msg = str(e)
            retry_after = _extract_retry_after_seconds(msg)

            if retry_after is None:
                retry_after = base_sleep * (2 ** attempt)

            retry_after += random.uniform(0.1, 0.5)

            print(f"[Retry {attempt}] sleeping {retry_after:.2f}s due to rate limit error: {e}")
            time.sleep(retry_after)

        except Exception as e:
            msg = str(e).lower()

            transient = any(x in msg for x in [
                "timeout",
                "temporarily unavailable",
                "connection",
                "server error",
                "internal error",
                "bad gateway",
                "gateway timeout",
            ])

            if not transient or attempt >= max_retries:
                raise

            sleep = base_sleep * (2 ** attempt) + random.uniform(0.1, 0.5)
            print(f"[Retry {attempt}] sleeping {sleep:.2f}s due to transient error: {e}")
            time.sleep(sleep)
            

# -------------------------
# Data models
# -------------------------

@dataclass
class LLMUsage:
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None


@dataclass
class LLMResponse:
    text: str
    usage: LLMUsage
    latency_ms: int
    provider: str
    model: str
    raw: Any = None
    json: Optional[Json] = None


# -------------------------
# Unified client
# -------------------------

class UnifiedLLMClient:
    """
    Provider-agnostic LLM client controlled entirely by config (roles dict).

    Expected config formats:
      A) full config: { "llm": { "roles": { ... } } }
      B) llm config:  { "roles": { ... } }
      C) roles dict directly: { "generator": {...}, "judge": {...} }
    """

    def __init__(self, incoming: Json):
        # normalize roles
        roles: Json

        # A) full config
        if isinstance(incoming, dict) and "llm" in incoming and isinstance(incoming["llm"], dict):
            roles = incoming["llm"].get("roles", {})
        # B) llm config
        elif isinstance(incoming, dict) and "roles" in incoming and isinstance(incoming["roles"], dict):
            roles = incoming["roles"]
        # C) roles dict directly
        elif isinstance(incoming, dict):
            roles = incoming
        else:
            roles = {}

        if not isinstance(roles, dict) or not roles:
            raise ValueError("LLM config must include roles with at least one role.")

        self.roles: Dict[str, Json] = roles
        self.cfg: Json = {"roles": self.roles}

    # -------------------------
    # Public API
    # -------------------------

    def validate_env(self) -> None:
        missing: List[str] = []
        for _, rcfg in self.roles.items():
            provider = (rcfg.get("provider") or "").lower()
            if provider == "openai":
                if not os.getenv("OPENAI_API_KEY"):
                    missing.append("OPENAI_API_KEY")
            elif provider == "gemini":
                if not os.getenv("GEMINI_API_KEY"):
                    missing.append("GEMINI_API_KEY")
            else:
                raise RuntimeError(f"Unknown provider '{provider}'")

        uniq = []
        seen = set()
        for k in missing:
            if k not in seen:
                uniq.append(k)
                seen.add(k)

        if uniq:
            raise RuntimeError(f"Missing required env vars: {', '.join(uniq)}")

    def call_text(
        self,
        *,
        role: str,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        max_output_tokens: Optional[int] = None,
        force_json: bool = False,
        json_schema: Optional[Dict[str, Any]] = None,
        schema_name: str = "output",
    ) -> LLMResponse:
        rcfg = self._get_role_cfg(role)
        provider = (rcfg.get("provider") or "").lower()

        if temperature is None:
            temperature = rcfg.get("temperature", None)
        if max_output_tokens is None:
            max_output_tokens = rcfg.get("max_output_tokens", None)

        if provider == "openai":
            return self._call_openai_text(
                model=str(rcfg["model"]),
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
                max_output_tokens=max_output_tokens,
                force_json=force_json,
                json_schema=json_schema,
                schema_name=schema_name,
                timeout_s=float(rcfg.get("timeout_s", 120.0)),
                service_tier=rcfg.get("service_tier"),
            )


        if provider == "gemini":
            return self._call_gemini_text(
                model=str(rcfg["model"]),
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
                max_output_tokens=max_output_tokens,
                force_json=force_json,
                timeout_s=float(rcfg.get("timeout_s", 120.0)),
            )

        raise RuntimeError(f"Unknown provider '{provider}' for role '{role}'")

    def call_json(
        self,
        *,
        role: str,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        max_output_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """
        Returns an LLMResponse with .json populated (or raises with debug info).

        Strategy:
          1) call_text(force_json=True)
          2) parse JSON
          3) if parse fails -> repair with LLM then parse again
        """
        # Attempt 1: native JSON-mode if possible + prompt hardening
        resp = self.call_text(
            role=role,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            force_json=True,
        )

        raw = (resp.text or "").strip()
        try:
            resp.json = extract_json_object(raw)
            return resp
        except Exception as e1:
            # Attempt 2: repair
            try:
                repaired_resp = self._repair_json_with_llm(
                    role=role,
                    broken_text=raw,
                    max_output_tokens=min(2000, max_output_tokens or 1200),
                )

                repaired_text = (repaired_resp.text or "").strip()
                repaired_resp.json = extract_json_object(repaired_text)

                # Keep traceability: attach the original raw too
                repaired_resp.raw = {"original_raw": raw, "repair_raw": repaired_resp.raw}
                return repaired_resp

            except Exception as e2:
                raise RuntimeError(
                    "Could not find JSON in model output.\n"
                    "Tried JSON-mode (if supported) + JSON-only prompt hardening + JSON extraction + JSON repair.\n"
                    f"Original error: {e1}\n"
                    f"Repair error: {e2}\n"
                    f"Raw output (first 800 chars): {raw[:800]!r}"
                ) from e2

    # -------------------------
    # Internals
    # -------------------------

    def _get_role_cfg(self, role: str) -> Json:
        if role not in self.roles:
            raise KeyError(f"Unknown role '{role}'. Available roles: {sorted(self.roles.keys())}")
        rcfg = self.roles[role]
        if "provider" not in rcfg or "model" not in rcfg:
            raise ValueError(f"Role '{role}' must specify provider and model.")
        return rcfg

    def _repair_json_with_llm(
        self,
        *,
        role: str,
        broken_text: str,
        max_output_tokens: Optional[int] = 1200,
    ) -> LLMResponse:
        system_prompt = (
            "You are a strict JSON repair tool.\n"
            "You will be given text that should be a single JSON object but may be invalid.\n"
            "Return ONLY a valid JSON object.\n"
            "Do not add commentary. Do not wrap in markdown fences."
        )
        user_prompt = (
            "Fix this into valid JSON. Keep the same data and keys.\n"
            "If something is missing, infer minimally.\n\n"
            "BROKEN_JSON:\n"
            f"{broken_text}"
        )

        # NOTE: do not force_json here — some providers/models behave weirdly when asked to
        return self.call_text(
            role=role,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=None,
            max_output_tokens=max_output_tokens,
            force_json=False,
        )

    # -------------------------
    # OpenAI implementation
    # -------------------------

    def _call_openai_text(
        self,
        *,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float],
        max_output_tokens: Optional[int],
        force_json: bool,
        json_schema: Optional[Dict[str, Any]] = None,
        schema_name: Optional[str] = None,
        timeout_s: float,
        service_tier: Optional[str] = None,
    ) -> LLMResponse:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("Missing OPENAI_API_KEY")

        try:
            from openai import OpenAI
        except Exception as e:
            raise RuntimeError("openai package import failed. Install with: pip install openai") from e

        client = OpenAI(api_key=api_key)

        # prompt hardening for JSON
        sys = system_prompt
        usr = user_prompt
        if force_json:
            sys = (
                sys.strip()
                + "\n\nReturn ONLY a single JSON object. No markdown. No prose. No extra keys."
            )

        # Some models reject non-default temperature; treat anything != 1 as "risky"
        temp_to_send = temperature
        if temp_to_send is not None and temp_to_send != 1:
            # We'll try with it, but be ready to retry without it on 400s.
            pass

        # Prefer Responses API first (better for GPT-5 family)
        def _responses_kwargs(with_temp: bool, *, schema_override: Optional[Dict[str, Any]] = None, force_json_override: Optional[bool] = None) -> Dict[str, Any]:
            kw: Dict[str, Any] = {
                "model": model,
                "input": [
                    {"role": "system", "content": sys},
                    {"role": "user", "content": usr},
                ],
                "timeout": timeout_s,
            }
            if max_output_tokens is not None:
                kw["max_output_tokens"] = int(max_output_tokens)
            if with_temp and temp_to_send is not None:
                kw["temperature"] = temp_to_send
            if service_tier:
                kw["service_tier"] = service_tier    

            schema_to_send = json_schema if schema_override is None else schema_override
            force_json_to_send = force_json if force_json_override is None else force_json_override
            if schema_to_send is not None:
                # Prefer Structured Outputs (JSON Schema) when supported.
                # Responses API expects this under text.format.
                kw["text"] = {
                    "format": {
                        "type": "json_schema",
                        "name": schema_name,
                        "strict": True,
                        "schema": schema_to_send,
                    }
                }
            elif force_json_to_send:
                # JSON mode fallback: valid JSON but not schema-validated.
                kw["text"] = {"format": {"type": "json_object"}}
                # Keep response_format for backward-compatible SDKs (some accept this).
                kw["response_format"] = {"type": "json_object"}
            return kw

        def _extract_responses_text(resp_obj: Any) -> str:
            """Best-effort extraction of assistant text from OpenAI Responses API objects.

            Handles both SDK object shapes and dict-like (model_dump) shapes, and the
            common pattern where `text` is an object like {"value": "..."}.
            """
            if resp_obj is None:
                return ""

            def _get(obj: Any, key: str, default=None):
                if obj is None:
                    return default
                if isinstance(obj, dict):
                    return obj.get(key, default)
                return getattr(obj, key, default)

            def _as_dict(obj: Any) -> Any:
                if isinstance(obj, dict):
                    return obj
                if hasattr(obj, "model_dump"):
                    try:
                        return obj.model_dump()
                    except Exception:
                        return obj
                return obj

            def _extract_text_from_content_block(block: Any) -> List[str]:
                out: List[str] = []
                b = _as_dict(block)
                # Dict or SDK object
                t = _get(b, "text", None)
                if isinstance(t, str) and t.strip():
                    out.append(t.strip())
                elif isinstance(t, dict):
                    v = t.get("value")
                    if isinstance(v, str) and v.strip():
                        out.append(v.strip())

                ot = _get(b, "output_text", None)
                if isinstance(ot, str) and ot.strip():
                    out.append(ot.strip())

                # Some events use {"type":"output_text","text":"..."}
                if isinstance(b, dict):
                    if b.get("type") in ("output_text", "text") and isinstance(b.get("text"), str) and b["text"].strip():
                        out.append(b["text"].strip())
                    if b.get("type") == "refusal" and isinstance(b.get("refusal"), str) and b["refusal"].strip():
                        out.append(b["refusal"].strip())
                return out

            def _extract_from_output_list(output_list: Any) -> List[str]:
                parts: List[str] = []
                if not isinstance(output_list, list):
                    return parts
                for item in output_list:
                    it = _as_dict(item)
                    # item.output_text
                    it_ot = _get(it, "output_text", None)
                    if isinstance(it_ot, str) and it_ot.strip():
                        parts.append(it_ot.strip())

                    content = _get(it, "content", None)
                    if isinstance(content, list):
                        for c in content:
                            parts.extend(_extract_text_from_content_block(c))
                return parts

            # 1) Preferred: resp.output (list of message items)
            output = _get(resp_obj, "output", None)
            parts = _extract_from_output_list(output)
            if parts:
                return "\n".join(parts).strip()

            # 2) Some SDKs expose output_text directly
            ot = _get(resp_obj, "output_text", None)
            if isinstance(ot, str) and ot.strip():
                return ot.strip()

            # 3) Dict-like fallbacks (model_dump)
            d = _as_dict(resp_obj)
            if isinstance(d, dict):
                parts = _extract_from_output_list(d.get("output"))
                if parts:
                    return "\n".join(parts).strip()
                if isinstance(d.get("output_text"), str) and d["output_text"].strip():
                    return d["output_text"].strip()

            return ""

        def _extract_usage(resp_obj: Any) -> LLMUsage:
            # Responses API usage varies; best-effort
            usage = getattr(resp_obj, "usage", None)
            if usage is not None:
                pt = getattr(usage, "input_tokens", None) or getattr(usage, "prompt_tokens", None)
                ct = getattr(usage, "output_tokens", None) or getattr(usage, "completion_tokens", None)
                tt = getattr(usage, "total_tokens", None)
                return LLMUsage(
                    prompt_tokens=int(pt) if pt is not None else None,
                    completion_tokens=int(ct) if ct is not None else None,
                    total_tokens=int(tt) if tt is not None else (int(pt) + int(ct) if pt is not None and ct is not None else None),
                )
            # fallback for dict
            if isinstance(resp_obj, dict) and "usage" in resp_obj:
                u = resp_obj["usage"] or {}
                pt = u.get("prompt_tokens") or u.get("input_tokens")
                ct = u.get("completion_tokens") or u.get("output_tokens")
                tt = u.get("total_tokens")
                return LLMUsage(
                    prompt_tokens=int(pt) if pt is not None else None,
                    completion_tokens=int(ct) if ct is not None else None,
                    total_tokens=int(tt) if tt is not None else (int(pt) + int(ct) if pt is not None and ct is not None else None),
                )
            return LLMUsage()

        # Attempt Responses API with temp (if any), then without temp on 400 unsupported_value
        start = time.time()
        resp_obj = None
        last_err: Optional[Exception] = None

        # 1) Responses API
        try:
            # try with temperature first (if set)
            resp_obj = _retry_openai_call(
                lambda: client.responses.create(**_responses_kwargs(with_temp=True))
            )
        except Exception as e:
            last_err = e
            msg = str(e)

            # Fallback 1: retry without temperature if the model rejects it
            if "temperature" in msg and ("unsupported" in msg or "Only the default" in msg):
                try:
                    resp_obj = _retry_openai_call(
                        lambda: client.responses.create(**_responses_kwargs(with_temp=False))
                    )
                    last_err = None
                except Exception as e2:
                    last_err = e2
                    msg = str(e2)

            # Fallback 2: if Structured Outputs (json_schema) isn't supported, fall back to JSON mode
            if resp_obj is None and (("json_schema" in msg) or ("text.format" in msg) or ("response_format" in msg)) and ("not supported" in msg or "unsupported" in msg):
                try:
                    resp_obj = _retry_openai_call(
                        lambda: client.responses.create(
                            **_responses_kwargs(with_temp=True, schema_override=None, force_json_override=True)
                        )
                    )
                    last_err = None
                except Exception as e3:
                    last_err = e3

        if resp_obj is not None:
            status = getattr(resp_obj, "status", None)
            if status == "incomplete":
                inc = getattr(resp_obj, "incomplete_details", None)
                reason = None
                if isinstance(inc, dict):
                    reason = inc.get("reason")
                else:
                    reason = getattr(inc, "reason", None)

                if reason == "max_output_tokens":
                    raise RuntimeError(
                        f"OpenAI response was incomplete due to max_output_tokens. "
                        f"Increase generator max_output_tokens (current={max_output_tokens}). "
                        f"Model={model}."
                    )
            latency_ms = int((time.time() - start) * 1000)
            text = _extract_responses_text(resp_obj)
            if not (text or "").strip():
                # Provide a small debug snippet to make response-shape issues explicit.
                debug_obj = None
                if hasattr(resp_obj, "model_dump"):
                    try:
                        debug_obj = resp_obj.model_dump()
                    except Exception:
                        debug_obj = None
                if debug_obj is None and isinstance(resp_obj, dict):
                    debug_obj = resp_obj
                snippet = ""
                if isinstance(debug_obj, dict):
                    try:
                        snippet = json.dumps(debug_obj, ensure_ascii=False)[:1200]
                    except Exception:
                        snippet = str(debug_obj)[:1200]
                raise RuntimeError(
                    "OpenAI call returned no extractable text (empty output). "
                    "This usually indicates a response-shape mismatch or an unexpected refusal/incomplete response. "
                    f"Model={model}. Debug snippet (first 1200 chars): {snippet!r}"
                )
            usage = _extract_usage(resp_obj)
            return LLMResponse(
                text=text or "",
                usage=usage,
                latency_ms=latency_ms,
                provider="openai",
                model=model,
                raw=resp_obj,
            )

        # 2) Fall back to chat.completions
        # For newer OpenAI SDK, `max_tokens` is deprecated for some models; use max_completion_tokens.
        from openai import BadRequestError  # type: ignore

        def _chat_kwargs(
            *,
            with_temp: bool = True,
            schema_override: Optional[Dict[str, Any]] = None,
            force_json_override: Optional[bool] = None,
        ) -> Dict[str, Any]:
            """
            Builds kwargs for Chat Completions fallback.

            - If a JSON Schema is available, uses response_format=json_schema (Structured Outputs).
            - Else, if force_json is enabled, uses response_format=json_object (JSON mode).
            """
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]

            kwargs: Dict[str, Any] = {
                "model": model,
                "messages": messages,
            }

            if with_temp and temperature is not None:
                kwargs["temperature"] = float(temperature)

            # Chat Completions uses max_tokens (not max_output_tokens)
            if max_output_tokens is not None:
                kwargs["max_tokens"] = int(max_output_tokens)
            
            if service_tier:
                kwargs["service_tier"] = service_tier

            schema_to_send = json_schema if schema_override is None else schema_override
            force_json_to_send = force_json if force_json_override is None else force_json_override

            # Structured Outputs (preferred)
            if schema_to_send:
                # Chat Completions structured outputs format
                kwargs["response_format"] = {
                    "type": "json_schema",
                    "json_schema": {
                        "name": (schema_name or "schema"),
                        "strict": True,
                        "schema": schema_to_send,
                    },
                }
            elif force_json_to_send:
                # JSON mode fallback
                kwargs["response_format"] = {"type": "json_object"}

            return kwargs


        start = time.time()
        try:
            chat = _retry_openai_call(
                lambda: client.chat.completions.create(**_chat_kwargs(with_temp=True))
            )
        except BadRequestError as e:
            # retry dropping temperature if unsupported
            msg = str(e)
            if "temperature" in msg and ("unsupported" in msg or "Only the default" in msg):
                chat = _retry_openai_call(
                    lambda: client.chat.completions.create(**_chat_kwargs(with_temp=False))
                )
            else:
                raise

        latency_ms = int((time.time() - start) * 1000)
        content = ""
        try:
            content = (chat.choices[0].message.content or "").strip()
        except Exception:
            content = ""

        usage = LLMUsage()
        u = getattr(chat, "usage", None)
        if u is not None:
            usage = LLMUsage(
                prompt_tokens=getattr(u, "prompt_tokens", None),
                completion_tokens=getattr(u, "completion_tokens", None),
                total_tokens=getattr(u, "total_tokens", None),
            )

        return LLMResponse(
            text=content,
            usage=usage,
            latency_ms=latency_ms,
            provider="openai",
            model=model,
            raw=chat,
        )

    # -------------------------
    # Gemini implementation (minimal safe stub)
    # -------------------------

    def _call_gemini_text(
        self,
        *,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float],
        max_output_tokens: Optional[int],
        force_json: bool,
        timeout_s: float,
    ) -> LLMResponse:
        """
        Gemini implementation with graceful compatibility:
        - Tries the newer Google GenAI SDK (google-genai) first
        - Falls back to google-generativeai if installed
        Env var: GEMINI_API_KEY (or GOOGLE_API_KEY)
        """
        t0 = time.time()

        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise RuntimeError("Missing GEMINI_API_KEY (or GOOGLE_API_KEY) for Gemini provider.")

        # If you want JSON-ish responses in Gemini, we can nudge it.
        # Gemini doesn't enforce OpenAI-style json_schema here; we keep it simple for judge use.
        if force_json:
            # Ensure "JSON" appears, and constrain output style
            system_prompt = (system_prompt or "") + "\n\nReturn ONLY valid JSON."

        full_prompt = f"{system_prompt.strip()}\n\n{user_prompt.strip()}".strip()

        text_out: str = ""
        raw_obj: Any = None
        usage = LLMUsage()

        # --- Attempt 1: google-genai (recommended)
        try:
            from google import genai  # type: ignore

            # Some versions expose types under genai.types
            client = genai.Client(api_key=api_key)

            gen_config = {}

            if temperature is not None:
                gen_config["temperature"] = float(temperature)
            if max_output_tokens is not None:
                gen_config["max_output_tokens"] = int(max_output_tokens)

            # If forcing JSON, some GenAI versions support response_mime_type
            if force_json:
                gen_config["response_mime_type"] = "application/json"

            # Use GenerateContentConfig if available; otherwise pass dict
            try:
                cfg = genai.types.GenerateContentConfig(**gen_config)  # type: ignore
            except Exception:
                cfg = gen_config

            resp = client.models.generate_content(
                model=model,
                contents=full_prompt,
                config=cfg,
            )

            raw_obj = resp

            # Extract text robustly
            # Most versions expose resp.text
            text_out = getattr(resp, "text", "") or ""

            # Some versions store candidates/parts
            if not text_out:
                try:
                    # candidates[0].content.parts[*].text
                    cands = getattr(resp, "candidates", None)
                    if cands:
                        parts = getattr(cands[0].content, "parts", [])  # type: ignore
                        chunks = []
                        for p in parts:
                            v = getattr(p, "text", None)
                            if isinstance(v, str):
                                chunks.append(v)
                        text_out = "".join(chunks).strip()
                except Exception:
                    pass

            # Usage if available
            um = getattr(resp, "usage_metadata", None)
            if um is not None:
                usage.prompt_tokens = getattr(um, "prompt_token_count", None)
                usage.completion_tokens = getattr(um, "candidates_token_count", None)
                usage.total_tokens = getattr(um, "total_token_count", None)

        except ImportError:
            # --- Attempt 2: google-generativeai (older)
            try:
                import google.generativeai as genai2  # type: ignore

                genai2.configure(api_key=api_key)

                gen_cfg = {}
                if temperature is not None:
                    gen_cfg["temperature"] = float(temperature)
                if max_output_tokens is not None:
                    gen_cfg["max_output_tokens"] = int(max_output_tokens)

                # response_mime_type exists in some versions through GenerationConfig
                if force_json:
                    gen_cfg["response_mime_type"] = "application/json"

                try:
                    generation_config = genai2.types.GenerationConfig(**gen_cfg)  # type: ignore
                except Exception:
                    generation_config = gen_cfg

                # system_instruction supported in many versions
                try:
                    m = genai2.GenerativeModel(model_name=model, system_instruction=system_prompt)
                    resp = m.generate_content(
                        user_prompt,
                        generation_config=generation_config,
                        request_options={"timeout": timeout_s},
                    )
                except Exception:
                    # if system_instruction not supported, inline it
                    m = genai2.GenerativeModel(model_name=model)
                    resp = m.generate_content(
                        full_prompt,
                        generation_config=generation_config,
                        request_options={"timeout": timeout_s},
                    )

                raw_obj = resp
                text_out = getattr(resp, "text", "") or ""

                # Usage sometimes available as resp.usage_metadata
                um = getattr(resp, "usage_metadata", None)
                if um is not None:
                    usage.prompt_tokens = getattr(um, "prompt_token_count", None)
                    usage.completion_tokens = getattr(um, "candidates_token_count", None)
                    usage.total_tokens = getattr(um, "total_token_count", None)

            except ImportError:
                raise RuntimeError(
                    "Gemini provider requires either `google-genai` or `google-generativeai`.\n"
                    "Install one:\n"
                    "  pip install google-genai\n"
                    "or\n"
                    "  pip install google-generativeai"
                )

        latency_ms = int((time.time() - t0) * 1000)

        # Fail loudly if empty — avoids silent bad judge runs
        if not (text_out or "").strip():
            raise RuntimeError(
                "Gemini call succeeded but returned empty text. "
                "Check model name, API key, or SDK compatibility."
            )

        return LLMResponse(
            text=text_out,
            usage=usage,
            latency_ms=latency_ms,
            provider="gemini",
            model=model,
            raw=raw_obj,
            json=None,
        )
