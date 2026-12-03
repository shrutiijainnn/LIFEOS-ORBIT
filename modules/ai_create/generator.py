import base64
import html
import json
import os
import re
import urllib.error
import urllib.request
import uuid

from modules.document_intelligence.processor import _call_gemini


ASPECT_DIMENSIONS = {
    "16:9": (960, 540),
    "1:1": (640, 640),
    "9:16": (540, 960),
    "4:3": (800, 600),
}


def _try_gemini_raster_image(prompt: str, style: str, aspect_ratio: str) -> bytes | None:
    """Attempt raster image generation if the API key has image-model quota."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    for model in ("gemini-3.1-flash-lite-image", "gemini-2.5-flash-image"):
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        payload = json.dumps(
            {
                "contents": [
                    {
                        "parts": [
                            {
                                "text": f"{prompt}. Style: {style}. Aspect ratio: {aspect_ratio}."
                            }
                        ]
                    }
                ],
                "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]},
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                parts = (
                    data.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [])
                )
                for p in parts:
                    inline = p.get("inlineData") or p.get("inline_data")
                    if inline and inline.get("data"):
                        return base64.b64decode(inline["data"])
        except Exception:
            continue
    return None


def _sanitize_svg(raw_svg: str, width: int, height: int) -> str | None:
    match = re.search(r"<svg[\s\S]*?</svg>", raw_svg, re.IGNORECASE)
    if not match:
        return None
    svg = match.group(0)
    # Strip scripts and inline JS event handlers for safe rendering
    svg = re.sub(r"<script[\s\S]*?</script>", "", svg, flags=re.IGNORECASE)
    svg = re.sub(r"\son\w+\s*=\s*(['\"]).*?\1", "", svg, flags=re.IGNORECASE)
    if "viewBox" not in svg:
        svg = svg.replace("<svg", f'<svg viewBox="0 0 {width} {height}"', 1)
    return svg


def _fallback_svg(prompt: str, category: str, style: str, width: int, height: int) -> str:
    safe_title = html.escape(prompt[:72] + ("..." if len(prompt) > 72 else ""))
    safe_cat = html.escape(f"{category} · {style}")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1e1b4b"/>
      <stop offset="50%" stop-color="#4338ca"/>
      <stop offset="100%" stop-color="#7c3aed"/>
    </linearGradient>
    <radialGradient id="glow" cx="72%" cy="32%" r="48%">
      <stop offset="0%" stop-color="#f472b6" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#1e1b4b" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="{width}" height="{height}" fill="url(#bgGrad)"/>
  <rect width="{width}" height="{height}" fill="url(#glow)"/>
  <circle cx="{int(width*0.75)}" cy="{int(height*0.32)}" r="{int(min(width,height)*0.22)}" fill="#c4b5fd" opacity="0.22"/>
  <circle cx="{int(width*0.75)}" cy="{int(height*0.32)}" r="{int(min(width,height)*0.15)}" fill="#e0e7ff" opacity="0.35"/>
  <path d="M0 {int(height*0.78)} Q {int(width*0.28)} {int(height*0.62)} {int(width*0.55)} {int(height*0.76)} T {width} {int(height*0.7)} L {width} {height} L 0 {height} Z" fill="#0f172a" opacity="0.72"/>
  <rect x="36" y="{height-118}" width="{width-72}" height="82" rx="14" fill="#0f172a" fill-opacity="0.68" stroke="#a5b4fc" stroke-opacity="0.35"/>
  <text x="58" y="{height-84}" fill="#c4b5fd" font-family="Inter, Segoe UI, sans-serif" font-size="15" font-weight="700">{safe_cat}</text>
  <text x="58" y="{height-56}" fill="#ffffff" font-family="Inter, Segoe UI, sans-serif" font-size="20" font-weight="700">{safe_title}</text>
</svg>"""


def generate_creation_asset(
    user_dir: str,
    prompt: str,
    category: str,
    output_type: str,
    style: str,
    aspect_ratio: str,
    reference_note: str = "",
) -> dict:
    """Create a real saved visual (.png/.svg) or text (.md) artifact."""
    os.makedirs(user_dir, exist_ok=True)
    width, height = ASPECT_DIMENSIONS.get(aspect_ratio, (960, 540))
    uid = uuid.uuid4().hex

    if output_type in ("image", "graphic"):
        # 1. Try real raster image model if key has quota
        png_bytes = _try_gemini_raster_image(prompt, style, aspect_ratio)
        if png_bytes:
            file_path = os.path.join(user_dir, f"{uid}.png")
            with open(file_path, "wb") as f:
                f.write(png_bytes)
            return {
                "file_path": file_path,
                "mime_kind": "image",
                "output_content": f"Generated raster image for: {prompt}",
                "engine": "gemini-image",
            }

        # 2. Generate detailed custom SVG illustration / graphic via Gemini Text AI
        svg_prompt = (
            f"Create a visually rich, artistic, multi-layered SVG artwork (viewBox='0 0 {width} {height}', width='{width}', height='{height}') "
            f"for this {category} request:\n"
            f"Prompt: {prompt}\n"
            f"Style: {style}\n"
            f"{('Reference note: ' + reference_note) if reference_note else ''}\n\n"
            f"Requirements:\n"
            f"- Output ONLY valid <svg ...>...</svg> XML markup, no markdown fences.\n"
            f"- Use rich linearGradient/radialGradient backgrounds, layered scenery or geometric shapes, shadows, highlights, and clean composition.\n"
            f"- Do NOT include <script> tags or external URLs."
        )
        ai_svg, _ = _call_gemini(svg_prompt)
        clean_svg = _sanitize_svg(ai_svg or "", width, height)
        engine = "gemini-svg"
        if not clean_svg:
            clean_svg = _fallback_svg(prompt, category, style, width, height)
            engine = "local-svg"

        file_path = os.path.join(user_dir, f"{uid}.svg")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(clean_svg)
        return {
            "file_path": file_path,
            "mime_kind": "svg",
            "output_content": clean_svg,
            "engine": engine,
        }

    if output_type == "video":
        script_prompt = (
            f"Create a concise 4-scene short video storyboard & script (approx 15 seconds) for: {prompt}\n"
            f"Style: {style}, Aspect Ratio: {aspect_ratio}.\n"
            f"Format each scene with Timing, Visual Shot, Camera Motion, and Voiceover/Caption."
        )
        script_text, _ = _call_gemini(script_prompt)
        if not script_text:
            script_text = (
                f"# Video Storyboard: {prompt}\n\n"
                f"Note: Live MP4 video rendering requires a dedicated video generation model. Below is your production-ready 4-scene storyboard:\n\n"
                f"- **Scene 1 (0:00-0:04)**: Establishing wide shot — {prompt} ({style} lighting).\n"
                f"- **Scene 2 (0:04-0:08)**: Close-up focal detail with gentle camera push-in.\n"
                f"- **Scene 3 (0:08-0:12)**: Dynamic mid-shot showing main action and atmosphere.\n"
                f"- **Scene 4 (0:12-0:15)**: Final hero frame with title overlay."
            )
        file_path = os.path.join(user_dir, f"{uid}.md")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(script_text)
        return {
            "file_path": file_path,
            "mime_kind": "text",
            "output_content": script_text,
            "engine": "storyboard",
        }

    # Content / Text creation
    text_prompt = (
        f"You are AI Create inside LIFEOS ORBIT. Create a polished, complete '{category}' "
        f"in a {style} style/tone.\n\nRequest: {prompt}"
    )
    text_out, err = _call_gemini(text_prompt)
    if not text_out:
        text_out = (
            f"# {category}: {prompt[:65]}\n\n"
            f"**Style:** {style}\n\n"
            f"## Structured Draft\n"
            f"- **Core Idea**: {prompt}\n"
            f"- **Key Points**:\n"
            f"  1. Clear opening & context\n"
            f"  2. Actionable details & examples\n"
            f"  3. Summary & next steps\n\n"
            f"*(Offline fallback — API note: {err})*"
        )
    file_path = os.path.join(user_dir, f"{uid}.md")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text_out)
    return {
        "file_path": file_path,
        "mime_kind": "text",
        "output_content": text_out,
        "engine": "gemini-text",
    }
