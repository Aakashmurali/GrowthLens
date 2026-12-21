"""Phase 4: Website & On-Page SEO Intelligence analyzer engine.

Includes SSRF-safe public URL validation, HTML parsing via BeautifulSoup,
optional broken-link sampling, weighted SEO scoring (0–100), and actionable
Problem → Suggestion recommendations.
"""

from __future__ import annotations

import ipaddress
import socket
import time
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from utils.validators import normalize_url

USER_AGENT = (
    "Mozilla/5.0 (compatible; GrowthLensSEOBot/0.4; "
    "+https://github.com/Aakashmurali/GrowthLens)"
)


def is_safe_public_url(url: str) -> tuple[bool, str]:
    """Validate that URL uses HTTP(S) and resolves only to public IP addresses.

    Blocks loopback, private LAN, link-local, and reserved addresses to prevent SSRF.
    """
    normalized = normalize_url(url)
    if not normalized:
        return False, "Please enter a website URL."

    parsed = urlparse(normalized)
    if parsed.scheme not in ("http", "https"):
        return False, "Only http:// and https:// URLs are supported."

    host = (parsed.hostname or "").strip().lower()
    if not host or "." not in host:
        return False, "Please enter a valid public domain (e.g., https://example.com)."

    if host in ("localhost", "localhost.localdomain") or host.endswith(".local"):
        return False, "Localhost and internal network addresses cannot be audited."

    try:
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        return False, f"Could not resolve domain '{host}'. Check the URL spelling."

    if not infos:
        return False, f"Could not resolve domain '{host}'."

    for info in infos:
        ip_str = info[4][0]
        try:
            ip_obj = ipaddress.ip_address(ip_str)
        except ValueError:
            return False, "Invalid resolved IP address."
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        ):
            return False, "Private or internal IP addresses cannot be audited."

    return True, normalized


def _extract_link_candidates(soup: BeautifulSoup, base_url: str) -> tuple[list[str], list[str], list[str]]:
    """Classify page anchor hrefs into (internal, external, check_candidates)."""
    base_host = (urlparse(base_url).hostname or "").lower().removeprefix("www.")
    internal: list[str] = []
    external: list[str] = []
    seen_candidates: set[str] = set()
    candidates: list[str] = []

    for anchor in soup.find_all("a", href=True):
        href = str(anchor["href"]).strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        full_url = urljoin(base_url, href)
        parsed = urlparse(full_url)
        if parsed.scheme not in ("http", "https"):
            continue
        # Drop fragments for link checking
        clean_url = full_url.split("#", 1)[0]
        link_host = (parsed.hostname or "").lower().removeprefix("www.")
        if link_host == base_host:
            internal.append(clean_url)
        else:
            external.append(clean_url)

        if clean_url not in seen_candidates:
            seen_candidates.add(clean_url)
            candidates.append(clean_url)

    return internal, external, candidates


def check_links_sample(
    urls: list[str],
    timeout: int = 5,
    max_links: int = 12,
) -> tuple[int, list[dict[str, Any]]]:
    """Check up to ``max_links`` public URLs and return (checked_count, broken_list)."""
    headers = {"User-Agent": USER_AGENT}
    broken: list[dict[str, Any]] = []
    checked = 0

    for target in urls[:max_links]:
        safe, normalized = is_safe_public_url(target)
        if not safe:
            continue
        checked += 1
        try:
            resp = requests.head(
                normalized,
                headers=headers,
                timeout=timeout,
                allow_redirects=True,
            )
            if resp.status_code in (403, 405, 501):
                resp = requests.get(
                    normalized,
                    headers=headers,
                    timeout=timeout,
                    allow_redirects=True,
                    stream=True,
                )
            if resp.status_code >= 400:
                broken.append({"url": normalized, "status": resp.status_code, "reason": resp.reason or "HTTP error"})
        except requests.RequestException as exc:
            broken.append({"url": normalized, "status": 0, "reason": type(exc).__name__})

    return checked, broken


def analyze_html(
    url: str,
    html_content: str,
    status_code: int = 200,
    load_time_ms: int = 0,
    broken_links: list[dict[str, Any]] | None = None,
    links_checked: int = 0,
) -> dict[str, Any]:
    """Pure HTML on-page SEO analyzer returning metrics, score (0–100), and issues.

    Safe to call directly in unit tests without making network requests.
    """
    normalized_url = normalize_url(url)
    parsed_url = urlparse(normalized_url)
    is_https = parsed_url.scheme == "https"
    broken_list = broken_links or []

    soup = BeautifulSoup(html_content or "", "html.parser")

    # Meta Title
    title_tag = soup.find("title")
    title = title_tag.get_text(" ", strip=True) if title_tag else ""
    title_len = len(title)

    # Meta Description
    desc_tag = soup.find("meta", attrs={"name": lambda v: isinstance(v, str) and v.lower() == "description"})
    meta_description = str(desc_tag.get("content", "")).strip() if desc_tag else ""
    desc_len = len(meta_description)

    # Canonical & Viewport
    canonical_tag = soup.find("link", attrs={"rel": lambda v: v and "canonical" in [x.lower() for x in (v if isinstance(v, list) else [v])]})
    canonical_url = str(canonical_tag.get("href", "")).strip() if canonical_tag else ""
    has_canonical = bool(canonical_url)

    viewport_tag = soup.find("meta", attrs={"name": lambda v: isinstance(v, str) and v.lower() == "viewport"})
    has_viewport = bool(viewport_tag and str(viewport_tag.get("content", "")).strip())

    # Open Graph tags
    og_title = soup.find("meta", attrs={"property": "og:title"})
    og_desc = soup.find("meta", attrs={"property": "og:description"})
    og_image = soup.find("meta", attrs={"property": "og:image"})
    og_tags = {
        "og:title": str(og_title.get("content", "")).strip() if og_title else "",
        "og:description": str(og_desc.get("content", "")).strip() if og_desc else "",
        "og:image": str(og_image.get("content", "")).strip() if og_image else "",
    }

    # Headings
    h1_list = [h.get_text(" ", strip=True) for h in soup.find_all("h1") if h.get_text(" ", strip=True)]
    h2_list = [h.get_text(" ", strip=True) for h in soup.find_all("h2") if h.get_text(" ", strip=True)]
    h1_count = len(h1_list)
    h2_count = len(h2_list)

    # Images & Alt text
    img_tags = soup.find_all("img")
    images_total = len(img_tags)
    missing_alt_samples: list[str] = []
    images_missing_alt = 0
    for img in img_tags:
        alt = img.get("alt")
        if alt is None or not str(alt).strip():
            images_missing_alt += 1
            if len(missing_alt_samples) < 10:
                src = str(img.get("src") or img.get("data-src") or "(inline/no src)").strip()
                missing_alt_samples.append(urljoin(normalized_url, src) if not src.startswith("(") else src)

    # Links
    internal_links, external_links, _ = _extract_link_candidates(soup, normalized_url)

    # Visible word count (clone-free text extraction excluding scripts/styles)
    body_soup = BeautifulSoup(html_content or "", "html.parser")
    for tag in body_soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    visible_text = body_soup.get_text(" ", strip=True)
    word_count = len([w for w in visible_text.split() if w])

    # Weighted SEO Score (max 100) + Issues & Suggestions
    score = 0
    issues: list[dict[str, str]] = []

    def add_issue(severity: str, category: str, problem: str, suggestion: str) -> None:
        issues.append(
            {
                "severity": severity,
                "category": category,
                "problem": problem,
                "suggestion": suggestion,
            }
        )

    # 1. HTTPS (10 pts)
    if is_https:
        score += 10
        add_issue("Good", "Security", "HTTPS is enabled.", "Keep your SSL certificate active and redirect HTTP to HTTPS.")
    else:
        add_issue(
            "Critical",
            "Security",
            "Website is using HTTP instead of HTTPS.",
            "Install an SSL certificate and force HTTPS redirects to protect visitors and rankings.",
        )

    # 2. Meta Title (18 pts)
    if not title:
        add_issue(
            "Critical",
            "Meta Title",
            "Meta title tag is missing.",
            "Add a concise, keyword-rich <title> (30–65 characters) describing your business and location.",
        )
    elif 30 <= title_len <= 65:
        score += 18
        add_issue("Good", "Meta Title", f"Meta title length is optimal ({title_len} chars).", "Great — include your primary keyword near the beginning.")
    elif title_len < 30:
        score += 10
        add_issue(
            "Warning",
            "Meta Title",
            f"Meta title is short ({title_len} chars).",
            "Expand the title to 30–65 characters by adding your core service or target city.",
        )
    else:
        score += 12
        add_issue(
            "Warning",
            "Meta Title",
            f"Meta title is too long ({title_len} chars) and may truncate in Google results.",
            "Trim the title to 30–65 characters so key words stay visible in search snippets.",
        )

    # 3. Meta Description (18 pts)
    if not meta_description:
        add_issue(
            "Critical",
            "Meta Description",
            "Meta description is missing.",
            "Add a compelling meta description (70–160 characters) with relevant keywords and a clear call-to-action.",
        )
    elif 70 <= desc_len <= 160:
        score += 18
        add_issue("Good", "Meta Description", f"Meta description length is optimal ({desc_len} chars).", "Periodically test stronger calls-to-action to boost click-through rate.")
    elif desc_len < 70:
        score += 10
        add_issue(
            "Warning",
            "Meta Description",
            f"Meta description is short ({desc_len} chars).",
            "Expand it to 70–160 characters highlighting benefits, products, and location.",
        )
    else:
        score += 12
        add_issue(
            "Warning",
            "Meta Description",
            f"Meta description is too long ({desc_len} chars).",
            "Keep meta descriptions under 160 characters to avoid truncation in Google results.",
        )

    # 4. H1 Heading (12 pts)
    if h1_count == 1:
        score += 12
        add_issue("Good", "Headings", "Exactly one H1 heading found.", "Maintain clear H1 → H2 hierarchy across key landing pages.")
    elif h1_count == 0:
        add_issue(
            "Critical",
            "Headings",
            "No H1 heading found on the page.",
            "Add a single descriptive H1 heading summarizing the main page topic and primary keyword.",
        )
    else:
        score += 6
        add_issue(
            "Warning",
            "Headings",
            f"Multiple H1 headings detected ({h1_count}).",
            "Use one primary H1 heading per page and convert secondary headings to H2/H3.",
        )

    # 5. H2 Structure (8 pts)
    if h2_count >= 2:
        score += 8
        add_issue("Good", "Headings", f"Good H2 structure ({h2_count} subheadings).", "Use secondary keywords naturally in H2 sections.")
    elif h2_count == 1:
        score += 5
        add_issue(
            "Warning",
            "Headings",
            "Only 1 H2 heading found.",
            "Break content into clear H2 sections (Services, Benefits, Testimonials, FAQs).",
        )
    else:
        add_issue(
            "Warning",
            "Headings",
            "No H2 subheadings found.",
            "Add descriptive H2 subheadings to improve readability and keyword relevance.",
        )

    # 6. Image Alt Text (12 pts)
    if images_total == 0:
        score += 8
        add_issue("Warning", "Images", "No <img> tags found on this page.", "Add optimized, descriptive images with alt text to boost engagement.")
    elif images_missing_alt == 0:
        score += 12
        add_issue("Good", "Images", f"All {images_total} image(s) have alt text.", "Keep alt descriptions concise and keyword-relevant.")
    else:
        ratio_ok = (images_total - images_missing_alt) / images_total
        score += round(12 * ratio_ok)
        sev = "Critical" if ratio_ok < 0.5 else "Warning"
        add_issue(
            sev,
            "Images",
            f"{images_missing_alt} of {images_total} image(s) are missing alt text.",
            "Add descriptive alt attributes to every meaningful image for accessibility and Google Image SEO.",
        )

    # 7. Mobile Viewport (6 pts)
    if has_viewport:
        score += 6
        add_issue("Good", "Mobile", "Mobile viewport meta tag is configured.", "Test mobile layout speed and tap-target spacing periodically.")
    else:
        add_issue(
            "Critical",
            "Mobile",
            "Viewport meta tag is missing.",
            'Add <meta name="viewport" content="width=device-width, initial-scale=1.0"> for mobile-friendliness.',
        )

    # 8. Canonical Tag (5 pts)
    if has_canonical:
        score += 5
        add_issue("Good", "Technical", "Canonical link tag is present.", "Ensure canonical points to the preferred HTTPS URL.")
    else:
        add_issue(
            "Warning",
            "Technical",
            "Canonical tag is missing.",
            'Add <link rel="canonical" href="..."> to prevent duplicate content issues.',
        )

    # 9. Content Depth (5 pts)
    if word_count >= 300:
        score += 5
        add_issue("Good", "Content", f"Strong visible text volume ({word_count:,} words).", "Keep content updated with customer FAQs and offers.")
    elif word_count >= 120:
        score += 3
        add_issue(
            "Warning",
            "Content",
            f"Moderate visible text ({word_count:,} words).",
            "Aim for 300+ helpful words on key landing pages to rank for local keywords.",
        )
    else:
        add_issue(
            "Warning",
            "Content",
            f"Thin visible content ({word_count:,} words).",
            "Add meaningful copy describing your products, pricing, location, and customer proof.",
        )

    # 10. Open Graph (3 pts)
    og_present = sum(1 for v in og_tags.values() if v)
    if og_present == 3:
        score += 3
        add_issue("Good", "Social Sharing", "Open Graph tags (title, description, image) are complete.", "Links shared on WhatsApp, Instagram, and LinkedIn will preview cleanly.")
    else:
        score += 1 if og_present > 0 else 0
        add_issue(
            "Warning",
            "Social Sharing",
            f"Only {og_present}/3 Open Graph tags found.",
            "Add og:title, og:description, and og:image so shared links show rich previews.",
        )

    # 11. Broken Links (3 pts bonus/penalty check)
    if not broken_list:
        score += 3
        if links_checked > 0:
            add_issue("Good", "Links", f"No broken links found among {links_checked} checked link(s).", "Re-run audits after major website updates.")
    else:
        add_issue(
            "Critical",
            "Links",
            f"{len(broken_list)} broken link(s) detected (out of {links_checked} checked).",
            "Update or remove broken links immediately to improve user experience and crawlability.",
        )

    score = max(0, min(100, int(score)))

    # Order Critical -> Warning -> Good
    severity_rank = {"Critical": 0, "Warning": 1, "Good": 2}
    issues.sort(key=lambda i: severity_rank.get(i["severity"], 3))

    return {
        "ok": True,
        "url": normalized_url,
        "seo_score": score,
        "status_code": int(status_code),
        "load_time_ms": int(load_time_ms),
        "title": title,
        "meta_description": meta_description,
        "h1_count": h1_count,
        "h2_count": h2_count,
        "images_total": images_total,
        "images_missing_alt": images_missing_alt,
        "internal_links": len(internal_links),
        "external_links": len(external_links),
        "broken_links_count": len(broken_list),
        "word_count": word_count,
        "has_canonical": has_canonical,
        "has_viewport": has_viewport,
        "issues": issues,
        "details": {
            "is_https": is_https,
            "canonical_url": canonical_url,
            "title_length": title_len,
            "description_length": desc_len,
            "h1_list": h1_list[:15],
            "h2_list": h2_list[:25],
            "missing_alt_samples": missing_alt_samples,
            "og_tags": og_tags,
            "links_checked": links_checked,
            "broken_links": broken_list,
        },
    }


def run_seo_audit(
    raw_url: str,
    check_broken_links: bool = True,
    timeout: int = 12,
) -> dict[str, Any]:
    """Fetch a live public website URL and execute full on-page SEO analysis."""
    safe, result_or_err = is_safe_public_url(raw_url)
    if not safe:
        return {"ok": False, "error": result_or_err}

    target_url = result_or_err
    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"}

    start = time.perf_counter()
    try:
        resp = requests.get(
            target_url,
            headers=headers,
            timeout=timeout,
            allow_redirects=True,
        )
    except requests.Timeout:
        return {"ok": False, "error": f"Request timed out after {timeout}s while loading {target_url}."}
    except requests.RequestException as exc:
        return {"ok": False, "error": f"Failed to fetch website: {exc}"}

    elapsed_ms = round((time.perf_counter() - start) * 1000)

    # Re-verify final redirected URL is still public
    final_safe, final_msg = is_safe_public_url(resp.url)
    if not final_safe:
        return {"ok": False, "error": f"Redirect blocked for safety: {final_msg}"}

    if resp.status_code >= 400:
        return {
            "ok": False,
            "error": f"Website returned HTTP {resp.status_code} ({resp.reason or 'Error'}). Unable to run SEO audit.",
        }

    soup = BeautifulSoup(resp.text, "html.parser")
    links_checked = 0
    broken_links: list[dict[str, Any]] = []

    if check_broken_links:
        _, _, candidates = _extract_link_candidates(soup, resp.url)
        links_checked, broken_links = check_links_sample(candidates, timeout=5, max_links=12)

    return analyze_html(
        url=resp.url,
        html_content=resp.text,
        status_code=resp.status_code,
        load_time_ms=elapsed_ms,
        broken_links=broken_links,
        links_checked=links_checked,
    )
