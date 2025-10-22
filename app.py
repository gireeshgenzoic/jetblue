import html
import io
import os
from typing import Dict, List, Optional
from urllib.parse import urlparse, urljoin

from dotenv import load_dotenv
import google.generativeai as genai
import requests
import streamlit as st
from bs4 import BeautifulSoup
from pypdf import PdfReader
from readability import Document

# Load environment variables from .env file
load_dotenv()


JETBLUE_SEARCH_URL: str = "https://www.jetblue.com/api/vertex-search"
MAX_DOWNLOAD_BYTES: int = 5 * 1024 * 1024  # 5 MB content cap
MAX_TEXT_CHARS: int = 300_000  # Truncate overly large texts
MAX_LINK_DEPTH: int = 3  # Maximum depth for nested link extraction
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Referer": "https://www.jetblue.com/",
}


def _extract_title(item: Dict) -> str:
    """Extract a human-friendly title from a search item with sensible fallbacks."""
    title = (
        item.get("title")
        or item.get("htmlTitle")
        or item.get("formattedUrl")
        or item.get("displayLink")
        or item.get("link")
        or "Untitled"
    )
    # The API can provide HTML-escaped titles; unescape for display
    return html.unescape(title)


@st.cache_data(ttl=300, show_spinner=False)
def search_help(query: str, top_k: int = 5) -> List[Dict[str, str]]:
    """Query JetBlue's help search API and return up to top_k results.

    Returns a list of dicts with keys: title, link.
    """
    if not query or not query.strip():
        return []

    params = {"q": query.strip()}
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json",
        "Referer": "https://www.jetblue.com/help"
    }
    try:
        response = requests.get(JETBLUE_SEARCH_URL, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        payload = response.json() if response.content else {}

    except requests.exceptions.Timeout:
        raise RuntimeError("Search request timed out. Please try again.")
    except requests.exceptions.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        raise RuntimeError(f"Search failed with HTTP status {status}.")
    except requests.exceptions.RequestException:
        raise RuntimeError("Network error while contacting JetBlue search API.")
    except ValueError:
        raise RuntimeError("Received invalid JSON from JetBlue search API.")

    items = payload.get("items") or []
    results: List[Dict[str, str]] = []
    for item in items[: max(0, int(top_k))]:
        link = item.get("link") or item.get("formattedUrl")
        if not link:
            # Skip entries without a usable link
            continue
        results.append({
            "title": _extract_title(item),
            "link": link,
        })

    return results

def _is_html_content(content_type: str) -> bool:
    return content_type and "text/html" in content_type.lower()


def _extract_pdf_text(url: str) -> str:
    """Extract text content from a PDF file.

    Downloads the PDF and extracts all text from all pages.
    Returns cleaned text with consistent spacing.
    """
    try:
        # Download PDF content
        r = requests.get(url, timeout=30, headers=DEFAULT_HEADERS)
        r.raise_for_status()

        # Check size
        content_length_hdr = r.headers.get("Content-Length")
        byte_cap = MAX_DOWNLOAD_BYTES

        if content_length_hdr and content_length_hdr.isdigit() and int(content_length_hdr) > byte_cap:
            return f"[Notice] PDF too large to process (> {byte_cap // (1024*1024)} MB)."

        pdf_data = r.content

        if len(pdf_data) > byte_cap:
            return f"[Notice] PDF too large to process (> {byte_cap // (1024*1024)} MB)."

        # Extract text from PDF
        pdf_file = io.BytesIO(pdf_data)
        reader = PdfReader(pdf_file)

        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text and page_text.strip():
                text_parts.append(page_text.strip())

        if not text_parts:
            return "[Notice] No readable text found in PDF."

        # Join all pages with double newline
        full_text = "\n\n".join(text_parts)

        # Truncate if too long
        if len(full_text) > MAX_TEXT_CHARS:
            full_text = full_text[:MAX_TEXT_CHARS] + "\n\n[Content truncated...]"

        return full_text

    except requests.exceptions.Timeout:
        return "[Error] PDF download timed out."
    except requests.exceptions.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        return f"[Error] HTTP {status} while downloading PDF."
    except requests.exceptions.RequestException:
        return "[Error] Network error while downloading PDF."
    except Exception as e:
        return f"[Error] Failed to extract PDF text: {str(e)}"


@st.cache_data(ttl=600, show_spinner=False)
def fetch_readable_text(url: str) -> str:
    """Fetch and return human-readable text from a URL (assumed HTML/text).

    Applies conservative size/time limits and safe fallbacks.
    """
    # Check for PDF files - extract their content
    if url.lower().endswith('.pdf'):
        return _extract_pdf_text(url)
    try:
        # Non-streaming to allow requests to auto-handle decompression
        r = requests.get(url, timeout=20, headers=DEFAULT_HEADERS)
        r.raise_for_status()
        content_type = (r.headers.get("Content-Type") or "").lower()

        content_length_hdr = r.headers.get("Content-Length")
        byte_cap = MAX_DOWNLOAD_BYTES

        if content_length_hdr and content_length_hdr.isdigit() and int(content_length_hdr) > byte_cap:
            return f"[Notice] Content too large to display (> {byte_cap // (1024*1024)} MB)."

        data = r.content

        if len(data) > byte_cap:
            data = data[:byte_cap]

    except requests.exceptions.Timeout:
        return "[Error] Fetch timed out."
    except requests.exceptions.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        return f"[Error] HTTP {status} while fetching content."
    except requests.exceptions.RequestException:
        return "[Error] Network error while fetching content."

    # Decide how to parse based on headers or URL
    try:
        if _is_html_content(content_type) or (not content_type):
            # Parse as HTML
            # Prefer response.text to ensure correct decoding
            html_text = None
            try:
                html_text = r.text
            except Exception:
                html_text = None

            text = _extract_text_from_html(
                (html_text or data).encode("utf-8") if isinstance(html_text, str) else data,
                original_html=html_text if isinstance(html_text, str) else None,
            )

            # For JetBlue URLs, try CMS API first
            if "jetblue.com" in url and (not text or len(text) < 200):
                try:
                    cms_content = fetch_jetblue_cms_content(url)
                    if cms_content and len(cms_content) > len(text or ""):
                        text = cms_content
                except Exception:
                    # Silently ignore CMS errors; keep original text
                    pass
        else:
            # Treat as generic text fallback
            text = data.decode("utf-8", errors="replace")
    except Exception:
        return "[Error] Failed to extract readable content."

    if not text:
        return "[Notice] No readable text found."

    if len(text) > MAX_TEXT_CHARS:
        return text[:MAX_TEXT_CHARS] + "\n\n[Truncated]"
    return text


def _extract_text_from_html(data: bytes, original_html: Optional[str] = None) -> str:
    soup = BeautifulSoup(data, "lxml")

    # 1) Prefer focused regions first
    for selector in ["main", '[role="main"]', "article"]:
        node = soup.select_one(selector)
        if node:
            # Remove only clearly non-content elements inside the region
            for t in node.find_all(["script", "style", "noscript"]):
                t.decompose()
            text = node.get_text("\n", strip=True)
            if text and text.strip():
                lines = [line for line in text.split("\n") if line.strip()]
                return "\n".join(lines)

    # 2) Light global cleanup (keep header/footer/aside in case content is nested there)
    for t in soup.find_all(["script", "style", "noscript"]):
        t.decompose()
    text = soup.get_text("\n", strip=True)
    lines = [line for line in text.split("\n") if line.strip()]
    if lines:
        return "\n".join(lines)

    # 3) Readability fallback on raw HTML if available
    if original_html:
        try:
            doc = Document(original_html)
            summary_html = doc.summary(html_partial=True)
            summary_soup = BeautifulSoup(summary_html, "lxml")
            for t in summary_soup.find_all(["script", "style", "noscript"]):
                t.decompose()
            text = summary_soup.get_text("\n", strip=True)
            lines = [line for line in text.split("\n") if line.strip()]
            if lines:
                return "\n".join(lines)
        except Exception:
            pass

    return ""


def _extract_links_from_cms_json(data: dict, base_url: str) -> List[Dict[str, str]]:
    """Extract links from JetBlue CMS JSON data.

    Returns list of dicts with keys: text, url.
    """
    links = []
    seen_urls = set()

    def extract_links_recursive(obj):
        if isinstance(obj, dict):
            # Look for bodyText arrays with content that might have links
            if "bodyText" in obj and isinstance(obj["bodyText"], list):
                for item in obj["bodyText"]:
                    if isinstance(item, dict) and "content" in item:
                        content_html = item.get("content", "")
                        if content_html:
                            # Parse HTML content for links
                            try:
                                soup = BeautifulSoup(content_html, "lxml")
                                for a_tag in soup.find_all("a", href=True):
                                    href = a_tag.get("href", "").strip()
                                    if not href or href.startswith("#") or href.startswith("javascript:"):
                                        continue

                                    absolute_url = urljoin(base_url, href)

                                    # Filter out non-content links
                                    lower_url = absolute_url.lower()
                                    skip_patterns = [
                                        "facebook.com", "twitter.com", "instagram.com",
                                        "linkedin.com", "youtube.com", "mailto:", "tel:",
                                        "/book", "/booking", "/login", "/signup", "/account"
                                    ]

                                    if any(pattern in lower_url for pattern in skip_patterns):
                                        continue

                                    link_text = a_tag.get_text(strip=True)
                                    if not link_text or len(link_text) > 200:
                                        continue

                                    if absolute_url not in seen_urls:
                                        seen_urls.add(absolute_url)
                                        links.append({
                                            "text": link_text,
                                            "url": absolute_url
                                        })
                            except Exception:
                                pass

            # Recurse into nested structures
            for value in obj.values():
                extract_links_recursive(value)
        elif isinstance(obj, list):
            for item in obj:
                extract_links_recursive(item)

    extract_links_recursive(data)
    return links


def fetch_jetblue_cms_content(url: str) -> str:
    """Fetch content from JetBlue's Magnolia CMS API.

    Returns plain text extracted from the CMS JSON response.
    """
    try:
        parsed = urlparse(url)
        if not parsed.hostname or "jetblue.com" not in parsed.hostname:
            return ""

        # Extract path from URL
        path = parsed.path
        if not path or path == "/":
            return ""

        # Build CMS API URL
        cms_url = f"https://www.jetblue.com/magnoliapublic/.rest/jetblue/v4/page/home{path}/"

        # Fetch JSON from CMS
        response = requests.get(cms_url, headers=DEFAULT_HEADERS, timeout=15)
        response.raise_for_status()

        data = response.json()

        # Recursively extract all content from bodyText, bodyTextWithImage, title, and content fields
        content_parts = []

        def extract_content(obj, is_section_header=False):
            if isinstance(obj, dict):
                # For section headers, extract title from data.title
                if is_section_header and "data" in obj:
                    section_data = obj["data"]
                    if isinstance(section_data, dict) and "title" in section_data and section_data["title"]:
                        title_text = section_data["title"].strip()
                        if title_text:
                            content_parts.append(f"<h2>{title_text}</h2>")
                    # Continue processing the data object
                    extract_content(section_data, is_section_header=False)
                    return  # Don't process the section header object further

                # Extract direct content field
                if "content" in obj and isinstance(obj["content"], str) and obj["content"].strip():
                    content_parts.append(obj["content"])

                # Extract from bodyText arrays
                if "bodyText" in obj and isinstance(obj["bodyText"], list):
                    for item in obj["bodyText"]:
                        if isinstance(item, dict) and "content" in item:
                            content_parts.append(item["content"])

                # Extract from bodyTextWithImage arrays
                if "bodyTextWithImage" in obj and isinstance(obj["bodyTextWithImage"], list):
                    for item in obj["bodyTextWithImage"]:
                        if isinstance(item, dict):
                            # Add title if exists
                            if "title" in item and item["title"]:
                                content_parts.append(f"<h3>{item['title']}</h3>")
                            # Add content if exists
                            if "content" in item and item["content"]:
                                content_parts.append(item["content"])

                # Special handling for sectionHeader arrays
                if "sectionHeader" in obj and isinstance(obj["sectionHeader"], list):
                    for section in obj["sectionHeader"]:
                        extract_content(section, is_section_header=True)
                else:
                    # Recurse into nested structures
                    for key, value in obj.items():
                        if key != "sectionHeader":  # Already handled above
                            extract_content(value, is_section_header=False)

            elif isinstance(obj, list):
                for item in obj:
                    extract_content(item, is_section_header=False)

        extract_content(data)

        if not content_parts:
            return ""

        # Join all content and strip HTML
        full_content = "\n\n".join(content_parts)
        soup = BeautifulSoup(full_content, "lxml")

        # Remove script/style tags
        for tag in soup(["script", "style"]):
            tag.decompose()

        text = soup.get_text("\n", strip=True)
        lines = [line for line in text.split("\n") if line.strip()]

        result = "\n".join(lines)
        if len(result) > MAX_TEXT_CHARS:
            result = result[:MAX_TEXT_CHARS] + "\n\n[Truncated]"

        return result

    except Exception:
        return ""


def _extract_links_from_html(html_content: str, base_url: str) -> List[Dict[str, str]]:
    """Extract all links from HTML content with their anchor text.

    Returns list of dicts with keys: text, url.
    Filters out navigation, social media, and other non-content links.
    """
    try:
        soup = BeautifulSoup(html_content, "lxml")
        links = []
        seen_urls = set()

        # Find all anchor tags
        for a_tag in soup.find_all("a", href=True):
            href = a_tag.get("href", "").strip()
            if not href or href.startswith("#") or href.startswith("javascript:"):
                continue

            # Convert relative URLs to absolute
            absolute_url = urljoin(base_url, href)

            # Filter out common non-content links
            lower_url = absolute_url.lower()
            skip_patterns = [
                "facebook.com", "twitter.com", "instagram.com", "linkedin.com",
                "youtube.com", "mailto:", "tel:", "/book", "/booking",
                "/login", "/signup", "/account", "#", "javascript:"
            ]

            if any(pattern in lower_url for pattern in skip_patterns):
                continue

            # Get link text
            link_text = a_tag.get_text(strip=True)
            if not link_text or len(link_text) > 200:  # Skip very long text
                continue

            # Skip duplicates
            if absolute_url in seen_urls:
                continue

            seen_urls.add(absolute_url)
            links.append({
                "text": link_text,
                "url": absolute_url
            })

        return links
    except Exception:
        return []


def _fetch_raw_html(url: str) -> Optional[str]:
    """Fetch raw HTML from a URL without parsing.

    Returns None on any error.
    """
    try:
        if url.lower().endswith('.pdf'):
            return None

        r = requests.get(url, timeout=20, headers=DEFAULT_HEADERS)
        r.raise_for_status()

        content_type = (r.headers.get("Content-Type") or "").lower()
        if not _is_html_content(content_type) and content_type:
            return None

        return r.text
    except Exception:
        return None


@st.cache_data(ttl=600, show_spinner=False)
def fetch_content_with_nested_links(url: str, max_depth: int = MAX_LINK_DEPTH) -> Dict:
    """Fetch content and recursively extract nested links up to max_depth.

    Returns dict with:
    - text: Main content text
    - links: List of nested link objects with their own content
    """
    result = {
        "text": "",
        "links": []
    }

    # If we've reached max depth, only fetch text without extracting links
    if max_depth <= 1:
        result["text"] = fetch_readable_text(url)
        return result

    # Fetch raw HTML first (needed for link extraction)
    html_content = _fetch_raw_html(url)

    # Fetch readable text content
    main_text = fetch_readable_text(url)
    result["text"] = main_text

    # If it's a PDF or error, stop here
    if main_text.startswith("[Error]") or main_text.startswith("[Notice]"):
        return result

    page_links = []

    # Extract links from raw HTML if available
    if html_content:
        page_links = _extract_links_from_html(html_content, url)

    # For JetBlue URLs, also try extracting links from CMS JSON
    if "jetblue.com" in url and len(page_links) < 3:  # If we found few or no links from HTML
        try:
            parsed = urlparse(url)
            path = parsed.path
            if path and path != "/":
                cms_url = f"https://www.jetblue.com/magnoliapublic/.rest/jetblue/v4/page/home{path}/"
                response = requests.get(cms_url, headers=DEFAULT_HEADERS, timeout=15)
                response.raise_for_status()
                cms_data = response.json()

                # Extract links from CMS JSON
                cms_links = _extract_links_from_cms_json(cms_data, url)
                page_links.extend(cms_links)

                # Remove duplicates
                seen = set()
                unique_links = []
                for link in page_links:
                    if link["url"] not in seen:
                        seen.add(link["url"])
                        unique_links.append(link)
                page_links = unique_links
        except Exception:
            pass  # Silently ignore CMS errors

    # Recursively fetch content for each link (up to depth limit)
    for link_info in page_links[:10]:  # Limit to first 10 links to avoid overwhelming
        nested_result = fetch_content_with_nested_links(
            link_info["url"],
            max_depth=max_depth - 1
        )

        result["links"].append({
            "text": link_info["text"],
            "url": link_info["url"],
            "content": nested_result["text"],
            "nested_links": nested_result["links"]
        })

    return result

def _format_content_with_nested_links(main_content: str, links: List[Dict], depth: int = 0) -> str:
    """Format main content and nested links into a single hierarchical text.

    Uses visual separators and indentation to show structure:
    - Main content at top
    - Nested links marked with arrows and indentation
    - Clear visual separators between sections

    Args:
        main_content: Main page content (only used at depth 0)
        links: List of link dicts with text, url, content, nested_links
        depth: Current nesting depth (for indentation)

    Returns:
        Formatted text string with all content hierarchically structured
    """
    output_parts = []

    # Add main content at the top level
    if depth == 0 and main_content:
        output_parts.append("=" * 80)
        output_parts.append("MAIN CONTENT")
        output_parts.append("=" * 80)
        output_parts.append(main_content.strip())
        output_parts.append("")

    # Process nested links
    if links:
        for link_data in links:
            link_text = link_data.get("text", "Link")
            link_url = link_data.get("url", "")
            link_content = link_data.get("content", "")
            nested_links = link_data.get("nested_links", [])

            # Create visual separator based on depth
            indent = "  " * depth
            arrow = "↳" if depth > 0 else "➤"

            # Add separator line
            output_parts.append("")
            output_parts.append(indent + "─" * (78 - len(indent)))

            # Add link header
            level_marker = f"LEVEL {depth + 1}" if depth > 0 else "NESTED LINK"
            output_parts.append(indent + f"{arrow} {level_marker}: {link_text}")
            output_parts.append(indent + f"   URL: {link_url}")
            output_parts.append(indent + "─" * (78 - len(indent)))

            # Add link content
            if link_content:
                # Indent the content
                content_lines = link_content.strip().split("\n")
                for line in content_lines:
                    output_parts.append(indent + "   " + line)
            else:
                output_parts.append(indent + "   [No content available]")

            # Recursively add nested links
            if nested_links and depth < MAX_LINK_DEPTH - 1:
                nested_text = _format_content_with_nested_links("", nested_links, depth + 1)
                if nested_text:
                    output_parts.append(nested_text)

    return "\n".join(output_parts)


def extract_search_keywords(question: str) -> str:
    """Use Gemini to extract better search keywords from a natural language question.

    Args:
        question: User's natural language question

    Returns:
        Optimized search keywords (2-6 words)
    """
    # Get API key from environment or Streamlit secrets
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets.get("GEMINI_API_KEY", "")
        except Exception:
            api_key = ""

    if not api_key:
        # Fallback to using the question as-is
        return question

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.0-flash-exp')

        prompt = f"""Extract 2-5 keywords from this question for searching an airline help database. Focus on the main topic and include ONE key synonym if helpful.

IMPORTANT: Keep it concise - use 2-3 core terms plus 1-2 synonyms maximum. Too many keywords make search too specific.

Examples:
- "do you serve goldfish crackers for kids for free?" → "goldfish snacks kids free"
- "what snacks do kids like?" → "kids snacks food"
- "can I bring my pet on the plane?" → "pet travel rules"
- "what's the baggage allowance?" → "baggage luggage allowance"
- "can I change my meal preference to vegan?" → "meal preference vegetarian change"

Question: {question}

Keywords (2-5 words):"""

        response = model.generate_content(prompt)
        keywords = response.text.strip()

        # Remove surrounding quotes if Gemini added them
        if keywords.startswith('"') and keywords.endswith('"'):
            keywords = keywords[1:-1].strip()
        elif keywords.startswith("'") and keywords.endswith("'"):
            keywords = keywords[1:-1].strip()

        # Fallback if response is empty or too long
        if not keywords or len(keywords) > 80:
            return question

        return keywords

    except Exception:
        # If API call fails, fallback to original question
        return question


def answer_question_with_gemini(question: str, context: str, sources: List[Dict[str, str]]) -> str:
    """Use Google Gemini to answer a question based on provided context.

    Args:
        question: The user's question
        context: Context from search results to use for answering
        sources: List of source dicts with 'title' and 'link' for citation

    Returns:
        AI-generated answer as a string with inline citations
    """
    # Get API key from environment or Streamlit secrets
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets.get("GEMINI_API_KEY", "")
        except Exception:
            api_key = ""

    if not api_key:
        return (
            "⚠️ **Gemini API key not configured.**\n\n"
            "Please set the GEMINI_API_KEY environment variable or add it to Streamlit secrets.\n"
            "Get your free API key at: https://aistudio.google.com/app/apikey"
        )

    try:
        # Configure Gemini API
        genai.configure(api_key=api_key)

        # Use gemini-2.0-flash-exp model
        model = genai.GenerativeModel('gemini-2.0-flash-exp')

        # Build source reference list for the AI
        source_list = "\n".join([
            f"[{i+1}] {src['title']} - {src['link']}"
            for i, src in enumerate(sources)
        ])

        # Build the prompt with citation instructions
        prompt = f"""You are a helpful JetBlue customer service assistant. Answer the user's question based ONLY on the information provided in the context below.

IMPORTANT: When you mention information from a source, cite it using [1], [2], [3] etc. corresponding to the source numbers below.

Available Sources:
{source_list}

Context from JetBlue help pages:
{context}

User Question: {question}

Instructions:
1. Provide a clear, concise answer in 2-3 paragraphs
2. Be friendly and helpful
3. Cite sources inline using [1], [2], etc. when referencing specific information
4. If the answer is not in the context, say so politely
5. At the end, add a "Sources:" section listing the sources you cited

Answer:"""

        # Generate response
        response = model.generate_content(prompt)

        return response.text

    except Exception as e:
        return f"⚠️ **Error calling Gemini API:** {str(e)}\n\nPlease check your API key and internet connection."


def main() -> None:
    st.set_page_config(page_title="JetBlue Help Search", page_icon="🛫", layout="centered")
    st.title("JetBlue Help Search 🤖")
    st.caption(
        "Ask questions in natural language and get AI-powered answers based on JetBlue's official help content. "
        "Powered by Google Gemini 2.0 Flash."
    )

    # Initialize session state for results
    if "search_results" not in st.session_state:
        st.session_state.search_results = None
    if "ai_answer" not in st.session_state:
        st.session_state.ai_answer = None

    with st.form("search-form", clear_on_submit=False):
        query = st.text_input(
            "Enter your question",
            placeholder="e.g., do you serve goldfish crackers for kids for free?",
        )
        submitted = st.form_submit_button("Search")

    if submitted:
        if not query or not query.strip():
            st.info("Please enter a search query.")
            return

        # Clear previous results and force rerun to show clean state
        if st.session_state.search_results is not None or st.session_state.ai_answer is not None:
            st.session_state.search_results = None
            st.session_state.ai_answer = None
            st.rerun()

        # Extract better search keywords from the question
        # Skip AI extraction if query is already short (4 words or less)
        word_count = len(query.strip().split())
        if word_count <= 4:
            search_keywords = query
        else:
            with st.spinner("Analyzing your question…"):
                search_keywords = extract_search_keywords(query)
                if search_keywords != query:
                    st.caption(f"🔍 Searching for: *{search_keywords}*")

        with st.spinner("Searching JetBlue help…"):
            try:
                results = search_help(search_keywords)
            except RuntimeError as err:
                st.error(str(err))
                return

        if not results:
            st.warning("No results found.")
            return

        # Store query and search results immediately (without AI answer yet)
        st.session_state.last_query = query
        st.session_state.search_results = [
            {"title": item["title"], "link": item["link"], "content_data": None}
            for item in results
        ]
        st.session_state.ai_answer = None

        # Don't rerun here - let the display section show first
        # The content loading will happen below

    # Create a placeholder for status messages at the top
    status_placeholder = st.empty()

    # Show status spinner if content is loading or AI is generating
    if st.session_state.search_results is not None:
        if st.session_state.search_results[0]["content_data"] is None:
            status_placeholder.info("⏳ Loading content from all results...")
        elif st.session_state.ai_answer == "LOADING":
            status_placeholder.info("🤖 AI summarizing...")

    # Display results from session state FIRST (if they exist)
    if st.session_state.search_results is not None:
        # Display AI Answer first (if available and not still loading)
        if st.session_state.ai_answer is not None and st.session_state.ai_answer != "LOADING":
            st.subheader("🤖 AI Answer")
            st.markdown(st.session_state.ai_answer)
            st.divider()

        # Display search results
        st.subheader("Search Results")
        st.caption("Top results from JetBlue help pages")

        for idx, item_data in enumerate(st.session_state.search_results, start=1):
            title = item_data["title"]
            link = item_data["link"]
            content_data = item_data.get("content_data")

            st.markdown(f"**{idx}. [{title}]({link})**")

            # Only show expander if content is loaded
            if content_data is not None:
                with st.expander("View Content", expanded=False):
                    # Format all content (main + nested) into a single hierarchical text
                    main_content = content_data.get("text", "")
                    nested_links = content_data.get("links", [])

                    if main_content or nested_links:
                        formatted_content = _format_content_with_nested_links(
                            main_content, nested_links
                        )

                        # Display in a single large text area
                        st.text_area(
                            f"All content for result {idx}",
                            value=formatted_content,
                            height=500,
                            disabled=True,
                            label_visibility="collapsed",
                            key=f"all_content_{idx}_{hash(str(st.session_state.ai_answer))}",
                        )
                    else:
                        st.info("No content available")

    # NOW fetch content in background if needed
    if st.session_state.search_results is not None and st.session_state.search_results[0]["content_data"] is None:
        # Fetch content (status message shown at top via status_placeholder)
        all_content_data = []
        for item in st.session_state.search_results:
            content_data = fetch_content_with_nested_links(item["link"])
            all_content_data.append({
                "title": item["title"],
                "link": item["link"],
                "content_data": content_data
            })

        # Store loaded content and rerun to display it
        st.session_state.search_results = all_content_data
        st.session_state.ai_answer = "LOADING"  # Flag to indicate AI is next
        st.rerun()

    # If content is loaded but AI answer is pending, generate it
    if (st.session_state.search_results is not None and
        st.session_state.search_results[0]["content_data"] is not None and
        st.session_state.ai_answer == "LOADING"):

        # Build context from all results
        context_parts = []
        for idx, item_data in enumerate(st.session_state.search_results, start=1):
            title = item_data["title"]
            link = item_data["link"]
            main_content = item_data["content_data"].get("text", "")
            nested_links = item_data["content_data"].get("links", [])

            # Format content
            formatted = _format_content_with_nested_links(main_content, nested_links)

            # Add to context with source info
            context_parts.append(f"--- Source {idx}: {title} ---\nURL: {link}\n\n{formatted}\n")

        full_context = "\n".join(context_parts)

        # Truncate context if too long (Gemini has token limits)
        max_context_chars = 100000  # ~25k tokens
        if len(full_context) > max_context_chars:
            full_context = full_context[:max_context_chars] + "\n\n[Context truncated due to length...]"

        # Prepare sources for citation
        sources = [{"title": item["title"], "link": item["link"]} for item in st.session_state.search_results]

        # Generate AI answer (status message shown at top via status_placeholder)
        if "last_query" in st.session_state:
            ai_answer = answer_question_with_gemini(st.session_state.last_query, full_context, sources)
        else:
            ai_answer = "Please submit your search again."

        # Store AI answer and rerun to show it on top
        st.session_state.ai_answer = ai_answer
        st.rerun()

    st.divider()
    st.caption(
        "Data via JetBlue search API. See: "
        "[jetblue.com/api/vertex-search](https://www.jetblue.com/api/vertex-search)"
    )


if __name__ == "__main__":
    main()


