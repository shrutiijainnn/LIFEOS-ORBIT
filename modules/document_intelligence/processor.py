import json
import os
import re
import urllib.error
import urllib.request
from collections import Counter


def _call_gemini(prompt: str) -> tuple[str | None, str | None]:
    """Call Gemini REST API if GEMINI_API_KEY is configured.

    Tries the configured model first, with automatic fallback to fast
    lightweight models if a transient 503/timeout occurs.
    Returns (text, error_message).
    """
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None, "missing_key"

    primary_model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
    candidate_models = []
    for m in (primary_model, "gemini-3.5-flash-lite"):
        if m not in candidate_models:
            candidate_models.append(m)

    payload = json.dumps(
        {"contents": [{"parts": [{"text": prompt}]}]}
    ).encode("utf-8")

    last_err = "Unknown error"
    for model in candidate_models:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                candidates = data.get("candidates") or []
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        return parts[0].get("text", "").strip(), None
                last_err = "Empty response from Gemini API."
        except urllib.error.HTTPError as exc:
            try:
                err_body = json.loads(exc.read().decode("utf-8"))
                msg = err_body.get("error", {}).get("message") or str(exc)
            except Exception:
                msg = str(exc)
            last_err = f"Gemini API error ({exc.code}): {msg}"
            if exc.code in (400, 401, 403):
                return None, last_err
        except Exception as exc:
            last_err = f"Gemini API request failed: {exc}"

    return None, last_err


def _split_sentences(text: str) -> list[str]:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return []
    sentences = re.split(r"(?<=[.!?])\s+", clean)
    return [s.strip() for s in sentences if len(s.strip()) > 15]


def _word_frequencies(text: str) -> Counter:
    stopwords = {
        "the", "and", "for", "that", "this", "with", "from", "are", "was", "were",
        "have", "has", "had", "not", "but", "you", "your", "can", "will", "into",
        "their", "they", "them", "been", "being", "about", "which", "when", "what",
        "where", "there", "these", "those", "also", "more", "than", "such", "only",
    }
    words = re.findall(r"[a-zA-Z]{3,}", text.lower())
    return Counter(w for w in words if w not in stopwords)


def smart_summary(text: str, filename: str) -> dict:
    if not text or len(text.strip()) < 20:
        return {
            "mode": "local",
            "title": "Smart Summary",
            "content": "Not enough readable text in this document to generate a summary.",
        }

    ai_out, _ = _call_gemini(
        f"Provide a clear, concise summary with 4-6 bullet points for the document '{filename}':\n\n{text[:12000]}"
    )
    if ai_out:
        return {"mode": "gemini", "title": "Smart Summary (Gemini AI)", "content": ai_out}

    sentences = _split_sentences(text)
    if not sentences:
        return {
            "mode": "local",
            "title": "Smart Summary",
            "content": text[:500] + ("..." if len(text) > 500 else ""),
        }

    freqs = _word_frequencies(text)
    scored = []
    for idx, sent in enumerate(sentences):
        words = re.findall(r"[a-zA-Z]{3,}", sent.lower())
        score = sum(freqs[w] for w in words) / max(len(words), 1)
        scored.append((score, idx, sent))

    top_count = min(5, max(2, len(sentences) // 3))
    top = sorted(sorted(scored, reverse=True)[:top_count], key=lambda x: x[1])
    bullets = "\n".join(f"• {item[2]}" for item in top)
    word_count = len(text.split())
    return {
        "mode": "local",
        "title": f"Smart Summary (Extractive · {word_count} words)",
        "content": bullets,
    }


def extract_information(text: str, filename: str) -> dict:
    if not text or len(text.strip()) < 10:
        return {
            "mode": "local",
            "title": "Extracted Information",
            "content": "No readable text available to extract entities from.",
        }

    emails = sorted(set(re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)))
    urls = sorted(set(re.findall(r"https?://[^\s\])>]+", text)))
    dates = sorted(
        set(
            re.findall(
                r"\b(?:\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4}|\d{4}-\d{2}-\d{2})\b",
                text,
                re.IGNORECASE,
            )
        )
    )
    numbers = sorted(set(re.findall(r"\b\d+(?:\.\d+)?%|\$\d+(?:,\d{3})*(?:\.\d+)?\b", text)))
    freqs = _word_frequencies(text)
    top_keywords = [w for w, _ in freqs.most_common(10)]

    lines = [
        f"Document: {filename}",
        f"Word Count: {len(text.split())} | Characters: {len(text)}",
        "",
        f"Top Keywords: {', '.join(top_keywords) if top_keywords else 'None detected'}",
        f"Dates Found: {', '.join(dates[:12]) if dates else 'None detected'}",
        f"Emails Found: {', '.join(emails[:10]) if emails else 'None detected'}",
        f"URLs Found: {', '.join(urls[:10]) if urls else 'None detected'}",
        f"Key Percentages / Amounts: {', '.join(numbers[:12]) if numbers else 'None detected'}",
    ]
    return {
        "mode": "local",
        "title": "Extracted Information",
        "content": "\n".join(lines),
    }


def ask_document(text: str, filename: str, question: str) -> dict:
    question = (question or "").strip()
    if not question:
        return {"mode": "local", "title": "Ask Document", "content": "Please enter a question about this document."}

    if not text or len(text.strip()) < 10:
        return {
            "mode": "local",
            "title": "Ask Document",
            "content": "This document has no readable text to answer questions from.",
        }

    ai_out, _ = _call_gemini(
        f"Answer the user's question using ONLY the provided document '{filename}'. "
        f"If the answer is not in the document, say so honestly.\n\n"
        f"Question: {question}\n\nDocument:\n{text[:12000]}"
    )
    if ai_out:
        return {"mode": "gemini", "title": "Answer (Gemini AI)", "content": ai_out}

    q_words = set(re.findall(r"[a-zA-Z0-9]{2,}", question.lower()))
    sentences = _split_sentences(text)
    if not sentences:
        return {
            "mode": "local",
            "title": "Document Search Result",
            "content": "Could not split document into sentences for matching.",
        }

    ranked = []
    for sent in sentences:
        s_words = set(re.findall(r"[a-zA-Z0-9]{2,}", sent.lower()))
        overlap = len(q_words & s_words)
        if overlap > 0:
            ranked.append((overlap, sent))

    ranked.sort(reverse=True)
    if not ranked:
        return {
            "mode": "local",
            "title": "Ask Document (Keyword Match)",
            "content": "No direct match found in the document for your question. Try different keywords or configure GEMINI_API_KEY in .env for semantic Q&A.",
        }

    top_matches = "\n\n".join(f"• {s}" for _, s in ranked[:4])
    return {
        "mode": "local",
        "title": "Relevant Passages from Document",
        "content": top_matches,
    }


def translate_document(text: str, filename: str, target_lang: str) -> dict:
    target_lang = (target_lang or "Hindi").strip()
    if not text or len(text.strip()) < 10:
        return {
            "mode": "local",
            "title": "Translate",
            "content": "No readable text available to translate.",
        }

    ai_out, ai_err = _call_gemini(
        f"Translate the following content from '{filename}' into {target_lang}. Preserve structure and formatting:\n\n{text[:8000]}"
    )
    if ai_out:
        return {"mode": "gemini", "title": f"Translated to {target_lang} (Gemini AI)", "content": ai_out}

    if ai_err == "missing_key":
        return {
            "mode": "api_required",
            "title": f"Translation to {target_lang}",
            "content": (
                f"Full AI translation to {target_lang} requires a Gemini API key.\n\n"
                "Add GEMINI_API_KEY=your_key inside a .env file in the project root and restart the server to enable live translation."
            ),
        }

    return {
        "mode": "error",
        "title": f"Translation to {target_lang}",
        "content": f"Unable to complete Gemini translation right now.\n\nDetails: {ai_err}",
    }


def convert_to_notes(text: str, filename: str) -> dict:
    if not text or len(text.strip()) < 15:
        return {
            "mode": "local",
            "title": "Structured Notes",
            "content": "Not enough readable text to convert into structured notes.",
        }

    ai_out, _ = _call_gemini(
        f"Convert the following document '{filename}' into clean, structured study/action notes with headings and bullet points:\n\n{text[:12000]}"
    )
    if ai_out:
        return {"mode": "gemini", "title": "Structured Notes (Gemini AI)", "content": ai_out}

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    summary = smart_summary(text, filename)["content"]
    key_lines = lines[:12]
    notes = [
        f"# Notes: {filename}",
        "",
        "## Key Takeaways",
        summary,
        "",
        "## Document Highlights",
    ]
    for ln in key_lines:
        notes.append(f"- {ln[:220]}")
    return {
        "mode": "local",
        "title": "Structured Notes",
        "content": "\n".join(notes),
    }
