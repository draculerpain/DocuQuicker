"""Fetch public university logos via Wikipedia / Wikimedia Commons API into docuquick/data/logos/<CODE>.png.

Uses batched Wikipedia API queries (up to 40 titles per request) and polite delays with
automatic backoff on HTTP 429 so scanning all 164 universities stays fast and rate-limit friendly.
"""

from __future__ import annotations

import argparse
import shutil
import time
from pathlib import Path

import requests

from docuquick.universities import UniversityPreset, load_universities

LOGOS_DIR = Path(__file__).parent / "data" / "logos"
HEADERS = {"User-Agent": "DocuQuick/2.0 (Educational report formatter; contact: local-app)"}


def find_local_logo(code: str, logos_dir: Path | None = None) -> Path | None:
    folder = logos_dir or LOGOS_DIR
    for ext in (".png", ".jpg", ".jpeg"):
        candidate = folder / f"{code}{ext}"
        if candidate.is_file() and candidate.stat().st_size > 1000:
            return candidate
    return None


def save_logo_to_cache(code: str, source_path: Path, logos_dir: Path | None = None) -> Path:
    folder = logos_dir or LOGOS_DIR
    folder.mkdir(parents=True, exist_ok=True)
    ext = source_path.suffix.lower()
    if ext not in (".png", ".jpg", ".jpeg"):
        ext = ".png"
    target = folder / f"{code}{ext}"
    if source_path.resolve() != target.resolve():
        shutil.copy2(source_path, target)
    return target


def _get_with_backoff(
    session: requests.Session,
    url: str,
    params: dict | None = None,
    timeout: int = 12,
    max_retries: int = 3,
) -> requests.Response | None:
    for attempt in range(max_retries):
        try:
            resp = session.get(url, params=params, headers=HEADERS, timeout=timeout)
            if resp.status_code == 429:
                wait_s = min(15.0, 2.0 * (attempt + 1))
                retry_after = resp.headers.get("Retry-After")
                if retry_after and retry_after.isdigit():
                    wait_s = min(20.0, float(retry_after))
                print(f"[429] Rate limited, sleeping {wait_s:.0f}s...", flush=True)
                time.sleep(wait_s)
                continue
            return resp
        except Exception:
            if attempt + 1 < max_retries:
                time.sleep(1.0)
    return None


def _batch_wikipedia_pngs(
    session: requests.Session,
    lang: str,
    title_to_codes: dict[str, list[str]],
    chunk_size: int = 40,
) -> dict[str, str]:
    """Query Wikipedia pageimages in batches of up to 40 titles. Returns {code: png_thumb_url}."""
    api_url = f"https://{lang}.wikipedia.org/w/api.php"
    titles = list(title_to_codes.keys())
    found_urls: dict[str, str] = {}

    for start in range(0, len(titles), chunk_size):
        chunk = titles[start : start + chunk_size]
        params = {
            "action": "query",
            "format": "json",
            "redirects": 1,
            "prop": "pageimages",
            "piprop": "thumbnail",
            "pithumbsize": 400,
            "titles": "|".join(chunk),
        }
        resp = _get_with_backoff(session, api_url, params=params)
        if resp is None or resp.status_code != 200:
            continue

        data = resp.json().get("query", {})
        # Map final resolved title back to original requested titles
        norm_map = {item["from"]: item["to"] for item in data.get("normalized", [])}
        redir_map = {item["from"]: item["to"] for item in data.get("redirects", [])}

        def resolve_final(t: str) -> str:
            cur = norm_map.get(t, t)
            seen: set[str] = set()
            while cur in redir_map and cur not in seen:
                seen.add(cur)
                cur = redir_map[cur]
            return cur

        final_to_thumb: dict[str, str] = {}
        for page in data.get("pages", {}).values():
            p_title = str(page.get("title", ""))
            thumb = str(page.get("thumbnail", {}).get("source", ""))
            if thumb and thumb.lower().split("?")[0].endswith(".png"):
                final_to_thumb[p_title] = thumb

        for orig_title in chunk:
            final_t = resolve_final(orig_title)
            thumb_url = final_to_thumb.get(final_t)
            if thumb_url:
                for code in title_to_codes[orig_title]:
                    found_urls.setdefault(code, thumb_url)

        time.sleep(0.4)

    return found_urls


_SKIP_IMAGE_TOKENS = (
    "commons-logo",
    "wikimedia",
    "wikipedia",
    "flag_of_",
    "ambox",
    "question_book",
    "edit-clear",
    "disambig",
    "portal",
    "nuvola",
    "crystal_clear",
    "star_full",
    "icon",
    "arrow",
    "symbol",
    "increase",
    "decrease",
    "steady",
    "red_pog",
    "map",
    "locat",
    "coat_of_arms",
    "emblem_of_vietnam",
    "quoc_huy",
    "quốc_huy",
    "đảng",
    "medal",
    "question_mark",
    "text_document",
    "missing",
    "placeholder",
)

_LOGO_TOKENS = ("logo", "emblem", "seal", "crest", "bieu", "biểu", "huy", "badge", "brand", "mark")


def _looks_like_school_logo(file_title: str, code: str) -> bool:
    low = file_title.lower()
    if not low.endswith((".png", ".svg")):
        return False
    if any(tok in low for tok in _SKIP_IMAGE_TOKENS):
        return False
    if any(tok in low for tok in _LOGO_TOKENS):
        return True
    code_low = code.lower()
    if len(code_low) >= 3 and code_low in low:
        return True
    return False


def _batch_wikipedia_embedded_logos(
    session: requests.Session,
    lang: str,
    unis: list[UniversityPreset],
    chunk_size: int = 20,
) -> dict[str, str]:
    """Scan Wikipedia article embedded images (`prop=images`) to find school logo PNG/SVG thumbnails."""
    api_url = f"https://{lang}.wikipedia.org/w/api.php"
    title_to_unis: dict[str, list[UniversityPreset]] = {}
    for u in unis:
        t = u.name_vi if lang == "vi" else u.name_en
        title_to_unis.setdefault(t, []).append(u)

    titles = list(title_to_unis.keys())
    candidate_files: dict[str, str] = {}  # code -> "File:..."

    for start in range(0, len(titles), chunk_size):
        chunk = titles[start : start + chunk_size]
        params = {
            "action": "query",
            "format": "json",
            "redirects": 1,
            "prop": "images",
            "imlimit": 500,
            "titles": "|".join(chunk),
        }
        resp = _get_with_backoff(session, api_url, params=params)
        if resp is None or resp.status_code != 200:
            continue
        data = resp.json().get("query", {})
        norm_map = {item["from"]: item["to"] for item in data.get("normalized", [])}
        redir_map = {item["from"]: item["to"] for item in data.get("redirects", [])}

        def resolve_final(t: str) -> str:
            cur = norm_map.get(t, t)
            seen: set[str] = set()
            while cur in redir_map and cur not in seen:
                seen.add(cur)
                cur = redir_map[cur]
            return cur

        page_images: dict[str, list[str]] = {}
        for page in data.get("pages", {}).values():
            p_title = str(page.get("title", ""))
            imgs = [str(im.get("title", "")) for im in page.get("images", [])]
            if imgs:
                page_images[p_title] = imgs

        for orig_title in chunk:
            final_t = resolve_final(orig_title)
            imgs = page_images.get(final_t, [])
            for u in title_to_unis[orig_title]:
                if u.code in candidate_files:
                    continue
                # Prefer exact "logo" PNG first, then SVG/other logo tokens
                scored: list[tuple[int, str]] = []
                for im_title in imgs:
                    if not _looks_like_school_logo(im_title, u.code):
                        continue
                    low = im_title.lower()
                    score = 0
                    if "logo" in low:
                        score += 10
                    if u.code.lower() in low:
                        score += 5
                    if low.endswith(".png"):
                        score += 3
                    scored.append((score, im_title))
                if scored:
                    scored.sort(key=lambda x: x[0], reverse=True)
                    candidate_files[u.code] = scored[0][1]
        time.sleep(0.35)

    if not candidate_files:
        return {}

    # Resolve File:... titles to real PNG thumbnail URLs in batches
    file_titles = list(set(candidate_files.values()))
    file_to_url: dict[str, str] = {}
    for start in range(0, len(file_titles), 30):
        chunk = file_titles[start : start + 30]
        params = {
            "action": "query",
            "format": "json",
            "prop": "imageinfo",
            "iiprop": "url|mime",
            "iiurlwidth": 400,
            "titles": "|".join(chunk),
        }
        resp = _get_with_backoff(session, api_url, params=params)
        if resp is None or resp.status_code != 200:
            continue
        data = resp.json().get("query", {})
        norm_map = {item["from"]: item["to"] for item in data.get("normalized", [])}
        rev_norm: dict[str, list[str]] = {}
        for f, t in norm_map.items():
            rev_norm.setdefault(t, []).append(f)

        for page in data.get("pages", {}).values():
            p_title = str(page.get("title", ""))
            info_list = page.get("imageinfo", [])
            if not info_list:
                continue
            info = info_list[0]
            thumb_url = str(info.get("thumburl") or info.get("url") or "")
            if thumb_url and thumb_url.lower().split("?")[0].endswith(".png"):
                file_to_url[p_title] = thumb_url
                for orig_f in rev_norm.get(p_title, []):
                    file_to_url[orig_f] = thumb_url
        time.sleep(0.35)

    result: dict[str, str] = {}
    for code, ftitle in candidate_files.items():
        if ftitle in file_to_url:
            result[code] = file_to_url[ftitle]
    return result


def _query_commons_logo(session: requests.Session, query: str) -> str | None:
    """Search Wikimedia Commons File namespace for a PNG logo/emblem thumbnail."""
    api_url = "https://commons.wikimedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrnamespace": 6,
        "gsrlimit": 5,
        "gsrsearch": f"{query} logo",
        "prop": "imageinfo",
        "iiprop": "url|mime",
        "iiurlwidth": 400,
    }
    resp = _get_with_backoff(session, api_url, params=params)
    if resp is None or resp.status_code != 200:
        return None
    pages = resp.json().get("query", {}).get("pages", {})
    for page in pages.values():
        title = str(page.get("title", "")).lower()
        if not any(k in title for k in ("logo", "emblem", "seal", "biểu", "huy")):
            continue
        info_list = page.get("imageinfo", [])
        if not info_list:
            continue
        info = info_list[0]
        mime = str(info.get("mime", "")).lower()
        thumb_url = str(info.get("thumburl") or info.get("url") or "")
        if ("png" in mime or "svg" in mime) and thumb_url.lower().split("?")[0].endswith(".png"):
            return thumb_url
    return None


def _query_wikipedia_image(session: requests.Session, lang: str, title: str) -> str | None:
    res = _batch_wikipedia_pngs(session, lang, {title: ["_single"]}, chunk_size=1)
    return res.get("_single")


def _download_image(session: requests.Session, url: str) -> bytes | None:
    resp = _get_with_backoff(session, url, timeout=12)
    if resp is not None and resp.status_code == 200 and len(resp.content) > 1200:
        ctype = resp.headers.get("Content-Type", "").lower()
        if "png" in ctype or url.lower().split("?")[0].endswith(".png"):
            return resp.content
    return None


def _search_and_fetch_logo(session: requests.Session, uni: UniversityPreset) -> bytes | None:
    for lang, title in (("vi", uni.name_vi), ("en", uni.name_en)):
        url = _query_wikipedia_image(session, lang, title)
        if url:
            blob = _download_image(session, url)
            if blob:
                return blob

    for q in (uni.name_en, f"{uni.code} Vietnam"):
        url = _query_commons_logo(session, q)
        if url:
            blob = _download_image(session, url)
            if blob:
                return blob
    return None


def fetch_single_logo(uni: UniversityPreset, logos_dir: Path | None = None) -> Path | None:
    """Fetch and cache a single university's PNG logo on demand (1-click friendly, avoids 429)."""
    folder = logos_dir or LOGOS_DIR
    folder.mkdir(parents=True, exist_ok=True)
    existing = find_local_logo(uni.code, logos_dir=folder)
    if existing and existing.suffix.lower() == ".png":
        return existing

    session = requests.Session()
    blob = _search_and_fetch_logo(session, uni)
    if blob is None:
        return existing
    out_path = folder / f"{uni.code}.png"
    out_path.write_bytes(blob)
    if existing and existing.resolve() != out_path.resolve():
        existing.unlink(missing_ok=True)
    return out_path


def fetch_all(
    limit: int | None = None,
    delay: float = 0.35,
    replace_jpg: bool = False,
    skip_commons: bool = False,
) -> tuple[int, int, int]:
    LOGOS_DIR.mkdir(parents=True, exist_ok=True)
    unis = load_universities()
    if limit is not None:
        unis = unis[:limit]

    to_fetch: list[UniversityPreset] = []
    skipped = 0
    for uni in unis:
        existing = find_local_logo(uni.code)
        if existing and not (replace_jpg and existing.suffix.lower() in (".jpg", ".jpeg")):
            skipped += 1
        else:
            to_fetch.append(uni)

    session = requests.Session()
    url_map: dict[str, str] = {}

    if to_fetch:
        # Step 1: Fast batched Wikipedia VI lookup (handles ~40 schools per HTTP request)
        vi_map: dict[str, list[str]] = {}
        for u in to_fetch:
            vi_map.setdefault(u.name_vi, []).append(u.code)
        print(f"Batch querying vi.wikipedia.org for {len(to_fetch)} schools...", flush=True)
        url_map.update(_batch_wikipedia_pngs(session, "vi", vi_map))

        # Step 2: Fast batched Wikipedia EN lookup for remaining schools
        remaining_en = [u for u in to_fetch if u.code not in url_map]
        if remaining_en:
            en_map: dict[str, list[str]] = {}
            for u in remaining_en:
                en_map.setdefault(u.name_en, []).append(u.code)
            print(f"Batch querying en.wikipedia.org for {len(remaining_en)} schools...", flush=True)
            url_map.update(_batch_wikipedia_pngs(session, "en", en_map))

        # Step 2b: Scan embedded article images (`prop=images`) on VI & EN Wikipedia
        # (catches logos when the Wikipedia lead image is a campus JPG photo!)
        rem_emb_vi = [u for u in to_fetch if u.code not in url_map]
        if rem_emb_vi:
            print(f"Scanning embedded images on vi.wikipedia.org for {len(rem_emb_vi)} schools...", flush=True)
            url_map.update(_batch_wikipedia_embedded_logos(session, "vi", rem_emb_vi))

        rem_emb_en = [u for u in to_fetch if u.code not in url_map]
        if rem_emb_en:
            print(f"Scanning embedded images on en.wikipedia.org for {len(rem_emb_en)} schools...", flush=True)
            url_map.update(_batch_wikipedia_embedded_logos(session, "en", rem_emb_en))

        # Step 3: Optional polite Wikimedia Commons search for schools still missing PNGs
        if not skip_commons:
            still_missing = [u for u in to_fetch if u.code not in url_map]
            print(f"Searching Wikimedia Commons for {len(still_missing)} remaining schools...", flush=True)
            for u in still_missing:
                url = _query_commons_logo(session, u.name_en)
                if url:
                    url_map[u.code] = url
                if delay > 0:
                    time.sleep(delay)

    downloaded = 0
    missing = 0
    print(f"Downloading {len(url_map)} discovered PNG logos...", flush=True)
    for uni in to_fetch:
        url = url_map.get(uni.code)
        if not url:
            missing += 1
            continue
        blob = _download_image(session, url)
        if blob is not None:
            existing = find_local_logo(uni.code)
            out_path = LOGOS_DIR / f"{uni.code}.png"
            out_path.write_bytes(blob)
            if existing and existing.resolve() != out_path.resolve():
                existing.unlink(missing_ok=True)
            downloaded += 1
            print(f"[OK] {uni.code} -> {out_path.name} ({len(blob)//1024} KB)", flush=True)
        else:
            missing += 1
        if delay > 0:
            time.sleep(delay)

    print(
        f"Summary: downloaded={downloaded}, skipped={skipped}, missing={missing}, total={len(unis)}",
        flush=True,
    )
    return downloaded, skipped, missing


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch university logos from Wikipedia/Wikimedia Commons API.")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of schools to fetch")
    parser.add_argument("--delay", type=float, default=0.35, help="Delay between requests in seconds")
    parser.add_argument("--replace-jpg", action="store_true", help="Try replacing cached .jpg photos with .png logos")
    parser.add_argument("--skip-commons", action="store_true", help="Only run fast batched Wikipedia lookups")
    args = parser.parse_args()
    fetch_all(limit=args.limit, delay=args.delay, replace_jpg=args.replace_jpg, skip_commons=args.skip_commons)


if __name__ == "__main__":
    main()
