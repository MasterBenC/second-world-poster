#!/usr/bin/env python3
"""Generate a 3:4 'The Second World' art poster from a photo via image APIs.

Zero third-party dependencies (uses Python 3 standard library only).
Supports:
  - Gemini REST API (default, requires GEMINI_API_KEY)
  - OpenAI-compatible /v1/images/edits API (requires OPENAI_API_KEY)
  - dry-run mode to inspect the prompt and request payload
"""

import argparse
import base64
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

DEFAULT_PROMPT_PATH = Path(__file__).resolve().parent.parent / "references" / "prompt-template.md"
DEFAULT_GEMINI_BASE = "https://generativelanguage.googleapis.com"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash-image"
DEFAULT_OPENAI_BASE = "https://api.openai.com"
DEFAULT_OPENAI_MODEL = "gpt-image-1"


def load_prompt(prompt_file: Path, extra_instruction: str | None) -> str:
    text = prompt_file.read_text(encoding="utf-8").strip()
    if extra_instruction:
        text = f"{text}\n\n【附加要求】\n{extra_instruction.strip()}"
    return text


def guess_mime(image_path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(image_path))
    return mime or "image/jpeg"


def build_gemini_payload(image_bytes: bytes, mime_type: str, prompt: str) -> dict:
    return {
        "contents": [
            {
                "parts": [
                    {
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": base64.b64encode(image_bytes).decode("ascii"),
                        }
                    },
                    {"text": prompt},
                ]
            }
        ],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {
                "aspectRatio": "3:4",
            },
        },
    }


def call_gemini(
    image_bytes: bytes,
    mime_type: str,
    prompt: str,
    api_key: str,
    api_base: str,
    model: str,
    timeout: int,
) -> bytes:
    url = f"{api_base.rstrip('/')}/v1beta/models/{model}:generateContent"
    payload = build_gemini_payload(image_bytes, mime_type, prompt)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    for candidate in data.get("candidates", []):
        for part in candidate.get("content", {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                return base64.b64decode(inline["data"])

    raise RuntimeError(f"No image returned by Gemini API. Response keys: {list(data.keys())}")


def encode_multipart(fields: dict[str, str], files: list[tuple[str, str, str, bytes]]) -> tuple[bytes, str]:
    boundary = f"----SecondWorldBoundary{uuid.uuid4().hex}"
    chunks: list[bytes] = []

    for name, value in fields.items():
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"))
        chunks.append(value.encode("utf-8"))
        chunks.append(b"\r\n")

    for field_name, filename, content_type, content in files:
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(
            f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'.encode("utf-8")
        )
        chunks.append(f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"))
        chunks.append(content)
        chunks.append(b"\r\n")

    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def call_openai_compatible(
    image_path: Path,
    image_bytes: bytes,
    mime_type: str,
    prompt: str,
    api_key: str,
    api_base: str,
    model: str,
    size: str,
    timeout: int,
) -> bytes:
    url = f"{api_base.rstrip('/')}/v1/images/edits"
    body, content_type = encode_multipart(
        fields={
            "model": model,
            "prompt": prompt,
            "size": size,
            "n": "1",
        },
        files=[("image", image_path.name, mime_type, image_bytes)],
    )
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": content_type,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    items = data.get("data", [])
    if not items:
        raise RuntimeError(f"No image returned by API. Response keys: {list(data.keys())}")

    first = items[0]
    if first.get("b64_json"):
        return base64.b64decode(first["b64_json"])
    if first.get("url"):
        with urllib.request.urlopen(first["url"], timeout=timeout) as img_resp:
            return img_resp.read()

    raise RuntimeError("API response contained neither 'b64_json' nor 'url'.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a 3:4 'The Second World' art poster from a photograph."
    )
    parser.add_argument("--input", required=True, type=Path, help="Path to source photograph.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("second_world_poster.png"),
        help="Output image file path (default: second_world_poster.png).",
    )
    parser.add_argument(
        "--provider",
        choices=["gemini", "openai", "dry-run"],
        default="gemini",
        help="API provider to use (default: gemini).",
    )
    parser.add_argument("--model", help="Override default model name for the selected provider.")
    parser.add_argument("--api-base", help="Override API base URL (useful for custom gateways).")
    parser.add_argument("--api-key", help="API key (defaults to GEMINI_API_KEY or OPENAI_API_KEY).")
    parser.add_argument(
        "--size",
        default="1024x1536",
        help="Image size for OpenAI-compatible APIs (default: 1024x1536).",
    )
    parser.add_argument(
        "--prompt-file",
        type=Path,
        default=DEFAULT_PROMPT_PATH,
        help="Path to prompt template markdown file.",
    )
    parser.add_argument(
        "--extra-instruction",
        help="Optional extra instruction appended to the prompt template.",
    )
    parser.add_argument("--timeout", type=int, default=180, help="HTTP timeout in seconds.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.input.is_file():
        print(f"Error: input image not found: {args.input}", file=sys.stderr)
        return 1
    if not args.prompt_file.is_file():
        print(f"Error: prompt file not found: {args.prompt_file}", file=sys.stderr)
        return 1

    prompt = load_prompt(args.prompt_file, args.extra_instruction)
    image_bytes = args.input.read_bytes()
    mime_type = guess_mime(args.input)

    if args.provider == "dry-run":
        preview = {
            "input": str(args.input),
            "mime_type": mime_type,
            "image_bytes": len(image_bytes),
            "aspect_ratio": "3:4",
            "prompt_chars": len(prompt),
            "prompt": prompt,
        }
        print(json.dumps(preview, ensure_ascii=False, indent=2))
        return 0

    try:
        if args.provider == "gemini":
            api_key = args.api_key or os.environ.get("GEMINI_API_KEY")
            if not api_key:
                print("Error: set GEMINI_API_KEY or pass --api-key.", file=sys.stderr)
                return 1
            out_bytes = call_gemini(
                image_bytes=image_bytes,
                mime_type=mime_type,
                prompt=prompt,
                api_key=api_key,
                api_base=args.api_base or DEFAULT_GEMINI_BASE,
                model=args.model or DEFAULT_GEMINI_MODEL,
                timeout=args.timeout,
            )
        else:
            api_key = args.api_key or os.environ.get("OPENAI_API_KEY")
            if not api_key:
                print("Error: set OPENAI_API_KEY or pass --api-key.", file=sys.stderr)
                return 1
            out_bytes = call_openai_compatible(
                image_path=args.input,
                image_bytes=image_bytes,
                mime_type=mime_type,
                prompt=prompt,
                api_key=api_key,
                api_base=args.api_base or DEFAULT_OPENAI_BASE,
                model=args.model or DEFAULT_OPENAI_MODEL,
                size=args.size,
                timeout=args.timeout,
            )
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        print(f"HTTP Error {exc.code}: {err_body}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(out_bytes)
    print(f"Saved poster to {args.output} ({len(out_bytes)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
