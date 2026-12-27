"""Vision escalation: cost estimation, credit reservation and page transcription."""

from __future__ import annotations

import base64
from decimal import Decimal

from django.conf import settings

from ai_engine.costing import calculate_cost_usd, calculate_credits, quantize_money
from ai_engine.gateway import GatewayError, get_gateway
from ai_engine.models import GatewayConfig, Power, Task
from ai_engine.providers import Usage
from ai_engine.routing import RoutingError, resolve_chain
from billing.services import reserve_credits

VISION_SYSTEM_PROMPT = (
    "You are an expert OCR and handwriting transcription engine for university study "
    "materials. Transcribe all visible text faithfully, preserve headings, bullet lists, "
    "tables, equations and mathematical notation, and keep the original language (English "
    "or Bengali). Fix only obvious OCR noise. Do not explain or add commentary. Return "
    "only the transcription."
)


class VisionUnavailable(Exception):
    pass


def image_mime(image_key: str) -> str:
    lower = (image_key or "").lower()
    if lower.endswith((".jpg", ".jpeg")):
        return "image/jpeg"
    if lower.endswith(".webp"):
        return "image/webp"
    return "image/png"


def build_vision_estimate(candidates: list[dict]) -> dict:
    count = len(candidates)
    if count <= 0:
        return {"available": False, "error": "No pages need vision review.", "pages": 0}
    try:
        cfg = GatewayConfig.load()
        plan = resolve_chain(Task.VISION_OCR, power=Power.MEDIUM, config=cfg)
    except (RoutingError, Exception) as exc:
        return {"available": False, "error": str(exc), "pages": count}
    prompt_tokens = int(getattr(settings, "VISION_ESTIMATE_PROMPT_TOKENS", 1100)) * count
    completion_tokens = int(getattr(settings, "VISION_ESTIMATE_COMPLETION_TOKENS", 500)) * count
    usage = Usage(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        image_count=count,
    )
    worst_cost = Decimal("0")
    worst_credits = Decimal("0")
    for model in plan.models:
        cost = calculate_cost_usd(model, usage)
        credits = calculate_credits(cost, config=cfg, model=model, route=plan.route)
        if credits > worst_credits:
            worst_credits = credits
            worst_cost = cost
    primary = plan.models[0]
    cost_usd = quantize_money(worst_cost)
    credits = quantize_money(worst_credits)
    return {
        "available": True,
        "pages": count,
        "page_numbers": [item["page_number"] for item in candidates],
        "provider": primary.provider,
        "model": primary.model_id,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "estimated_cost_usd": str(cost_usd),
        "estimated_cost_bdt": str(quantize_money(cost_usd * cfg.usd_to_bdt_rate)),
        "estimated_credits": str(credits),
        "usd_to_bdt_rate": str(cfg.usd_to_bdt_rate),
        "service_fee_percent": str(cfg.service_fee_percent),
    }


def reserve_vision_credits(run):
    estimate = run.vision_estimate or {}
    if not estimate.get("available"):
        raise VisionUnavailable(
            estimate.get("error") or "Vision model is not configured for this deployment."
        )
    try:
        credits = Decimal(str(estimate.get("estimated_credits") or "0"))
    except Exception as exc:
        raise VisionUnavailable("Vision cost estimate is invalid.") from exc
    attempt = run.vision_attempt + 1
    reference = f"extraction:{run.id}:vision:{attempt}"
    reservation = reserve_credits(run.document.owner, credits, reference)
    return reservation, attempt, reference


def vision_messages(page, image_bytes: bytes, *, image_key: str, reasons: list[str]) -> list[dict]:
    mime = image_mime(image_key)
    encoded = base64.b64encode(image_bytes).decode("ascii")
    draft = (page.text or "").strip()
    instruction = (
        f"Transcribe page {page.page_number}. Detection reasons: "
        f"{', '.join(reasons) or 'vision review'}. Preserve equations and line breaks."
    )
    if draft:
        instruction += f"\n\nOCR draft to verify (may contain errors):\n{draft[:3000]}"
    return [
        {"role": "system", "content": VISION_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": instruction},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime};base64,{encoded}"},
                },
            ],
        },
    ]


def transcribe_page(run, page, image_bytes: bytes, *, reasons: list[str]):
    messages = vision_messages(
        page,
        image_bytes,
        image_key=page.image_key or run.version.file_key,
        reasons=reasons,
    )
    gateway = get_gateway()
    try:
        result = gateway.complete(
            Task.VISION_OCR,
            messages,
            power=Power.MEDIUM,
            user=run.document.owner,
            max_tokens=int(getattr(settings, "VISION_MAX_TOKENS", 1200)),
        )
    except GatewayError as exc:
        raise VisionUnavailable(str(exc)) from exc
    text = (result.text or "").strip()
    if not text:
        raise VisionUnavailable("The vision model returned no text.")
    return result, text
