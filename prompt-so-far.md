# JetBlue Help Search - Streamlit App

## Overview
A Python Streamlit application with AI-powered question answering for JetBlue help content. Users can ask questions in natural language, and the app uses Google Gemini 2.0 Flash to generate intelligent answers based on comprehensive context extracted from JetBlue's official help pages. The app recursively extracts content from nested links (up to 3 levels deep) and PDFs, providing complete information without requiring users to click through multiple pages.

**Key Capabilities:**
- Ask questions in natural language (e.g., "do you serve goldfish crackers for kids for free?")
- AI-powered answers using Google Gemini 2.0 Flash
- Intelligent keyword extraction for better search results
- Comprehensive content extraction from nested links and PDFs
- Source attribution with expandable full content view

## API Discovery
JetBlue's help page (jetblue.com/help) uses an internal search API:
- **API Endpoint**: `https://www.jetblue.com/api/vertex-search`
- **Query Parameter**: `q` (the search query)

### Example API Calls:
1. `https://www.jetblue.com/api/vertex-search?q=meal`
2. `https://www.jetblue.com/api/vertex-search?q=how%20can%20i%20get%20refund%20for%20my%20meal%20i%20refused%20to%20take%20in%20the%20flight`

### Sample API Response Structure:
```json
{
  "totalSize": 4,
  "attributionToken": "...",
  "summary": {},
  "items": [
    {
      "displayLink": "www.jetblue.com",
      "formattedUrl": "https://www.jetblue.com/...",
      "htmlFormattedUrl": "https://www.jetblue.com/...",
      "htmlSnippet": "Jun 27, 2025 ...",
      "htmlTitle": "JetBlue Airways Contract of Carriage",
      "id": "0",
      "link": "https://www.jetblue.com/magnoliapublic/dam/ui-assets/p/contract_of_carriage.pdf",
      "name": "projects/.../documents/0",
      "pagemap": {...},
      "snippet": "Jun 27, 2025 ... Such a refund shall...",
      "title": "JetBlue Airways Contract of Carriage"
    },
    ...
  ]
}
```

## Features

### 1. AI-Powered Question Answering (NEW - PRIMARY FEATURE)

**Problem Statement:** Users want to ask questions in natural language and get direct answers without manually searching through multiple help pages.

**Solution:** Integration with Google Gemini 2.0 Flash API for intelligent question answering.

**Complete Workflow:**

1. **User asks a question** in natural language
   - Example: "do you serve goldfish crackers for kids for free?"

2. **AI extracts optimal search keywords**
   - Uses Gemini API to convert questions into effective search terms
   - Example: "do you serve goldfish crackers for kids for free?" → "goldfish snacks free"
   - Displays extracted keywords to user: "🔍 Searching for: *goldfish snacks free*"
   - Falls back to original question if API unavailable

3. **Search with optimized keywords**
   - Searches JetBlue's vertex-search API with extracted keywords
   - Gets top 5 most relevant results

4. **Extract comprehensive content from all results**
   - Fetches content from all 5 search results
   - Recursively extracts content from nested links (up to 3 levels)
   - Extracts text from PDF documents
   - Builds complete context (~100K characters max)

5. **Generate AI answer with citations**
   - Sends question + full context + source list to Gemini API
   - AI generates natural language answer based ONLY on extracted content
   - Answer includes inline citations [1], [2], [3] referencing sources
   - AI adds "Sources:" section at end with clickable links
   - Answer is concise (2-3 paragraphs), friendly, and helpful

6. **Display results**
   - **AI Answer shown FIRST** with 🤖 icon
   - Markdown formatted for readability
   - **Inline citations [1], [2] link to source documents**
   - **"Sources:" section at end lists all cited pages with links**
   - Below AI answer: "📄 Source Documents" section
   - Each source has expandable content viewer
   - All content shown in single unified text area per result

**API Configuration:**
- Uses Google Gemini 2.0 Flash (`gemini-2.0-flash-exp` model)
- API key loaded from `.env` file (primary), environment variable, or Streamlit secrets
- Graceful fallback if API key not configured
- Error handling for API failures

**Key Features:**
- Natural language question understanding
- Intelligent search keyword extraction
- Context-aware answer generation
- **Inline source citations [1], [2], [3] for verification**
- **Clickable "Sources:" section with full URLs**
- Source attribution and transparency
- Works with complex multi-part questions
- Handles questions about specific items (e.g., goldfish crackers)

**Example Answer with Citations:**
```
Yes, Goldfish crackers are one of the complimentary snacks offered on
JetBlue flights [1]. Other free snacks include Chifles® Plantain Chips,
Biscoff® cookies, and Quaker® Chewy Chocolate Chip Granola Bars [1].

Please note that some snacks may not be available on all flights [1].

Sources:
[1] Food & Beverages | JetBlue - https://www.jetblue.com/.../snacks-drinks
[2] Nutritional Information | JetBlue - https://www.jetblue.com/.../nutritional-information
```

### 2. Search Functionality
- Text input for user queries
- AI-enhanced keyword extraction from natural language questions
- Calls JetBlue's vertex-search API with optimized keywords
- Returns top 5 results with title and link
- Handles errors gracefully (timeouts, network errors, invalid responses)

### 3. Unified Content Display
- **AI Answer displayed prominently at top** with 🤖 icon
- Below: "📄 Source Documents" section showing all search results
- Each result shows title as a clickable link
- Under each result, expandable "View Content" section
- **All content (main + nested links) in single unified text area**
- Hierarchical formatting with visual separators:
  - `===` for main content header
  - `───` for nested link separators
  - `➤` arrow for first-level nested links
  - `↳` arrow for deeper nested links
  - Indentation for visual hierarchy
- All 5 results remain visible; users can expand/collapse each independently
- Scrollable text area (500px height) for comfortable reading

### 4. Nested Link Extraction
**Problem Statement:** Many search result pages contain important links to related content (PDFs, other web pages). Users would need to manually click through each link to read all related information.

**Solution:** Recursive link extraction with configurable depth limit.

**Key Features:**
- Automatically extracts all content links from search result pages
- Recursively fetches content from nested links up to 3 levels deep
- Handles both PDF files and HTML pages
- Filters out navigation, social media, and booking links
- Displays nested content in a hierarchical, indented format
- Each nested link has its own expandable content viewer

**Example Use Case:**
When searching for "transatlantic dining menus", the result page shows links like:
- "Eastbound breakfast" → PDF menu
- "Eastbound lunch/dinner" → PDF menu
- "See Mint menus here" → Another web page (which may have its own nested links)
- "See snacks & drinks" → Another web page

The app automatically extracts and displays content from all these nested links without requiring manual clicking.

**Depth Limit:**
- Level 1: Main search result page
- Level 2: Links found on search result page
- Level 3: Links found on Level 2 pages
- Level 4: Links found on Level 3 pages (max depth reached, no further extraction)

**PDF Handling:**
- PDFs are automatically detected by URL extension (`.pdf`)
- Text content is extracted from all pages using `pypdf` library
- Extracted text is cleaned and formatted with consistent spacing
- PDF files are processed but no links are extracted from within PDFs (recursion stops)
- Size limits apply (5MB max) to prevent memory issues
- Handles multi-page PDFs with page breaks preserved

### 5. Content Extraction Challenge & Solution

#### The Problem
JetBlue's website is a Single Page Application (SPA) that:
- Loads empty HTML with custom elements like `<jb-ssr></jb-ssr>`
- Injects actual content dynamically after page load
- Fetches real content from Magnolia CMS backend
- Standard HTML parsing returns empty content

#### Discovery Process
1. Initial HTML fetch returned mostly empty page with custom elements
2. Browser inspection showed content appeared after page load
3. Network tab analysis revealed CMS API calls
4. Pattern identified: `https://www.jetblue.com/magnoliapublic/.rest/jetblue/v4/page/home{PATH}/`

#### The Solution: Dual Content Extraction Strategy

**Strategy 1: Standard HTML Parsing** (for non-JetBlue or simple pages)
- Uses BeautifulSoup to parse HTML
- Prioritizes content regions: `main`, `[role="main"]`, `article`
- Removes script/style tags
- Falls back to readability-lxml for better extraction
- Returns cleaned text with empty lines removed

**Strategy 2: JetBlue CMS API** (for jetblue.com URLs)
- Detects JetBlue URLs
- Constructs CMS API URL: `https://www.jetblue.com/magnoliapublic/.rest/jetblue/v4/page/home{PATH}/`
- Fetches JSON response from Magnolia CMS
- **Recursively extracts content from multiple sources:**
  - `sectionHeader[].data.title` - Main section titles (e.g., "Free snacks", "Free cold beverages")
  - `bodyText[].content` - Standard body text content
  - `bodyTextWithImage[].content` - Content blocks with associated images
  - `bodyTextWithImage[].title` - Subsection titles
  - `content` fields - Direct content fields
- Strips HTML tags from content
- Returns plain text with proper section hierarchies

**Implementation Logic:**
```python
def fetch_readable_text(url: str) -> str:
    # 1. Fetch URL with proper headers
    # 2. Try standard HTML parsing first
    # 3. For JetBlue URLs with poor results, try CMS API
    # 4. Use whichever returns better content
```

### 5. Nested Link Extraction from SPA Challenge

Since JetBlue's pages are SPAs, the raw HTML doesn't contain the actual links - they're injected by JavaScript. The solution involves a **triple extraction strategy**:

**Strategy 1: Extract from Raw HTML**
- Parse HTML fetched from the URL
- Use BeautifulSoup to find all `<a>` tags
- Filter out non-content links (social media, navigation, booking)
- Convert relative URLs to absolute URLs

**Strategy 2: Extract from CMS JSON** (for JetBlue URLs)
- When HTML extraction yields few/no links, fetch from CMS API
- Recursively search JSON for `bodyText` arrays
- Parse HTML content within `bodyText` to find embedded links
- Combine with HTML-extracted links and remove duplicates

**Strategy 3: Recursive Content Fetching**
- For each extracted link, fetch its content
- Extract links from that content (repeat up to depth limit)
- Build a tree structure of nested links and content

**Link Filtering:**
Links are filtered to include only content-relevant URLs:
- ✅ Include: JetBlue content pages, PDF documents, help articles
- ❌ Exclude: Social media (Facebook, Twitter, Instagram, LinkedIn, YouTube)
- ❌ Exclude: Functional links (mailto:, tel:, booking, login, signup)
- ❌ Exclude: Anchor links (#) and JavaScript links
- ❌ Exclude: Links with no anchor text or very long anchor text (>200 chars)

**Performance Optimizations:**
- Limit to first 10 links per page to avoid overwhelming the system
- Cache all content fetches for 10 minutes
- Stop recursion at PDF files
- Stop recursion when max depth (3 levels) is reached

### 6. Unified Content Formatting

**Problem:** Users had to expand multiple sections to view main content and each nested link separately.

**Solution:** Format all content (main + nested links) into a single hierarchical text display.

**Format Structure:**
```
================================================================================
MAIN CONTENT
================================================================================
[Main page content here]


──────────────────────────────────────────────────────────────────────────────
➤ NESTED LINK: Link Title
   URL: https://example.com/link
──────────────────────────────────────────────────────────────────────────────
   [Content from this link, indented]
   [All lines have 3-space indentation]

  ──────────────────────────────────────────────────────────────────────────
  ↳ LEVEL 2: Deeper Nested Link
     URL: https://example.com/deeper
  ──────────────────────────────────────────────────────────────────────────
     [Even deeper content with more indentation]
```

**Visual Hierarchy:**
- Main content: No indentation, `===` separator
- Level 1 nested: `➤` arrow, `───` separator, 3-space indent
- Level 2+ nested: `↳` arrow, 2-space additional indent per level
- Each URL shown for reference
- All displayed in single scrollable text area (500px height)

### 7. Content Extraction Details

**JetBlue CMS API Pattern:**
- Base URL: `https://www.jetblue.com/magnoliapublic/.rest/jetblue/v4/page/home`
- Append the page path from original URL
- Add trailing slash
- Example:
  - Original: `https://www.jetblue.com/travel-agents/special-meal-codes`
  - CMS API: `https://www.jetblue.com/magnoliapublic/.rest/jetblue/v4/page/home/travel-agents/special-meal-codes/`

**JSON Response Structure:**
```json
{
  "page": {
    "bodyText": [
      {
        "content": "<p>HTML content here</p>",
        "type": "richText"
      }
    ],
    "sections": [
      {
        "bodyText": [...]
      }
    ]
  }
}
```

**Extraction Algorithm:**
1. Recursively traverse JSON object
2. Find all `bodyText` arrays
3. Extract `content` fields from array items
4. Combine all content pieces
5. Parse HTML with BeautifulSoup
6. Remove script/style tags
7. Extract plain text
8. Clean up empty lines

## Technical Implementation

### Dependencies
```python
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
```

**Required Packages (requirements.txt):**
```
streamlit>=1.37.0
requests>=2.32.0
beautifulsoup4>=4.12.3
lxml>=5.3.0
brotli>=1.1.0
readability-lxml>=0.8.1
pypdf>=3.17.0
google-generativeai>=0.8.0
python-dotenv>=1.0.0
```

### Key Functions

1. **`search_help(query: str, top_k: int = 5)`**
   - Queries JetBlue search API
   - Returns list of dicts with title and link
   - Cached for 5 minutes
   - Error handling for network issues

2. **`extract_search_keywords(question: str)` (NEW - AI FUNCTION)**
   - Uses Gemini API to extract optimal search keywords from natural language questions
   - Example: "do you serve goldfish crackers for kids for free?" → "goldfish snacks free"
   - Provides example prompts to guide the AI
   - Falls back to original question if API unavailable or errors occur
   - Returns 2-4 word keyword string optimized for search

3. **`answer_question_with_gemini(question: str, context: str, sources: List[Dict])` (NEW - AI FUNCTION)**
   - Primary AI answering function
   - Takes user's question, comprehensive context, and source list for citations
   - Configures Gemini API with API key from environment/.env/secrets
   - Uses `gemini-2.0-flash-exp` model
   - Builds source reference list with [1], [2], [3] numbering
   - Instructs AI to cite sources inline and add "Sources:" section at end
   - Builds prompt instructing AI to answer based ONLY on provided context
   - Returns natural language answer (2-3 paragraphs) with citations
   - Error handling with user-friendly messages
   - Shows setup instructions if API key missing

4. **`_format_content_with_nested_links(main_content: str, links: List[Dict], depth: int)` (NEW)**
   - Formats all content into single hierarchical text
   - Adds visual separators (===, ───) and arrows (➤, ↳)
   - Indents content based on nesting depth
   - Recursively processes nested links
   - Returns single formatted string for display in text area

5. **`_extract_pdf_text(url: str)`**
   - Extracts text content from PDF files
   - Downloads PDF with timeout protection (30 seconds)
   - Uses pypdf's PdfReader to extract text from all pages
   - Applies size limits (5MB max)
   - Returns cleaned text with page breaks preserved
   - Handles errors gracefully with [Error]/[Notice] messages
   - Truncates content if exceeds 300K characters

6. **`fetch_readable_text(url: str)`**
   - Fetches and extracts readable content from any URL
   - Detects PDF files by extension and extracts their text content
   - Applies size limits (5MB content cap)
   - Timeout protection (20 seconds for HTML, 30 for PDFs)
   - Tries HTML parsing first
   - Falls back to CMS API for JetBlue URLs
   - Cached for 10 minutes

7. **`fetch_content_with_nested_links(url: str, max_depth: int = 3)`**
   - Main function for recursive link extraction
   - Fetches content and extracts all content links from page
   - Recursively fetches nested links up to max_depth
   - Returns dict with:
     - `text`: Main content text
     - `links`: List of nested link objects (each with text, url, content, nested_links)
   - Cached for 10 minutes
   - Handles both HTML and CMS JSON link extraction

8. **`_extract_links_from_html(html_content: str, base_url: str)`**
   - Extracts links from raw HTML
   - Converts relative URLs to absolute
   - Filters out non-content links
   - Returns list of dicts with text and url

9. **`_extract_links_from_cms_json(data: dict, base_url: str)`**
   - Extracts links from JetBlue CMS JSON data
   - Recursively searches bodyText arrays
   - Parses HTML within content fields to find links
   - Returns list of dicts with text and url

10. **`_fetch_raw_html(url: str)`**
    - Fetches raw HTML without processing
    - Returns None for PDFs or errors
    - Used for link extraction

11. **`fetch_jetblue_cms_content(url: str)`**
    - Builds CMS API URL from page URL
    - Fetches JSON from Magnolia CMS
    - Recursively extracts all bodyText content (bodyText, bodyTextWithImage, section titles)
    - Returns plain text

12. **`_extract_text_from_html(data: bytes, original_html: Optional[str])`**
    - Prioritizes main/article/[role="main"] regions
    - Removes script/style/noscript tags
    - Falls back to readability-lxml
    - Returns cleaned text

### Configuration
```python
JETBLUE_SEARCH_URL = "https://www.jetblue.com/api/vertex-search"
MAX_DOWNLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_TEXT_CHARS = 300_000  # Truncate large texts
MAX_LINK_DEPTH = 3  # Maximum depth for nested link extraction (NEW)

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36...",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Referer": "https://www.jetblue.com/",
}
```

## Usage

### Installation

**1. Install Dependencies:**
```bash
pip install -r requirements.txt
```

Or manually:
```bash
pip install streamlit requests beautifulsoup4 lxml readability-lxml pypdf google-generativeai python-dotenv
```

**2. Get Gemini API Key:**
- Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
- Sign in with Google account
- Click "Create API Key"
- Copy the API key

**3. Configure API Key (Option A - Recommended):**

Create `.env` file in project root:
```bash
cp .env.example .env
```

Edit `.env` and add your API key:
```
GEMINI_API_KEY=your-api-key-here
```

**Alternative Option B - Environment Variable:**
```bash
export GEMINI_API_KEY="your-api-key-here"
```

**Alternative Option C - Streamlit Secrets:**

Create `.streamlit/secrets.toml`:
```toml
GEMINI_API_KEY = "your-api-key-here"
```

### Running the App
```bash
streamlit run app.py
```

App opens at `http://localhost:8501`

### User Workflow (AI-Powered)
1. **Ask a question** in natural language (e.g., "do you serve goldfish crackers for kids for free?")
2. Click "Search" button
3. **View AI-generated answer first** (displayed prominently with 🤖 icon)
4. Scroll down to see "📄 Source Documents" used to generate the answer
5. Expand any source document to view full content
6. All content (main + nested links) shown in unified text area with visual hierarchy
7. Read through hierarchically formatted content with clear separators
8. Explore nested links and PDF content inline without clicking

## Error Handling

### Search Errors
- Timeout: "Search request timed out. Please try again."
- HTTP errors: "Search failed with HTTP status {status}."
- Network errors: "Network error while contacting JetBlue search API."
- Invalid JSON: "Received invalid JSON from JetBlue search API."

### Content Fetch Errors
- Timeout: "[Error] Fetch timed out."
- HTTP errors: "[Error] HTTP {status} while fetching content."
- Network errors: "[Error] Network error while fetching content."
- Parse errors: "[Error] Failed to extract readable content."
- No content: "[Notice] No readable text found."
- Too large: "[Notice] Content too large to display (> 5 MB)."

## Performance Optimizations

### Caching
- Search results cached for 5 minutes (`@st.cache_data(ttl=300)`)
- Content fetches cached for 10 minutes (`@st.cache_data(ttl=600)`)
- Reduces redundant API calls
- Improves response time for repeated searches

### Size Limits
- 5MB content download cap
- 300K character text truncation
- 20-second fetch timeout
- Prevents memory issues and long waits

### Lazy Loading
- Content only fetched when expander is opened
- Uses Streamlit's spinner for loading feedback
- Each result loads independently

## UI Components

### Main Interface
- Title: "JetBlue Help Search"
- Caption explaining functionality
- Search form with text input and submit button
- Results section with numbered links
- Expandable content sections
- Footer with API attribution

### Streamlit Features Used
- `st.form()` for search submission
- `st.expander()` for collapsible content
- `st.text_area()` for scrollable content display
- `st.spinner()` for loading indicators
- `st.error()`, `st.warning()`, `st.info()` for user feedback

## Key Learnings

1. **SPA Content Extraction**: Modern SPAs require inspecting network traffic to find backend APIs
2. **CMS Architecture**: JetBlue uses Magnolia CMS with predictable REST API patterns
3. **Fallback Strategy**: Always have multiple extraction methods (HTML parsing + API access)
4. **Browser DevTools**: Network tab with HAR export is invaluable for API discovery
5. **Content Detection**: Check if HTML parsing returns sufficient content before accepting results
6. **Link Extraction from SPA**: Since SPAs inject links via JavaScript, extract links from both raw HTML AND CMS JSON data
7. **Recursive Depth Limits**: Always implement depth limits for recursive operations to prevent infinite loops and overwhelming requests
8. **Link Filtering**: Filter out non-content links (navigation, social media, functional) to focus on valuable content
9. **Performance Considerations**: Limit number of links per page (10) and use caching to avoid redundant API calls
10. **CMS Content Variety**: JetBlue's CMS uses multiple content field types (`bodyText`, `bodyTextWithImage`, direct `content` fields) that must all be extracted
11. **Section Hierarchy**: CMS data has nested section structures - must extract titles at all levels (sectionHeader titles, subsection titles)
12. **Testing Extraction**: Always test with real URLs to verify all content is extracted, not just the last section
13. **PDF Content Extraction**: PDFs contain valuable content (menus, documents) that should be extracted and displayed inline rather than just linking to them
14. **PDF Recursion Control**: While PDFs should have their content extracted, they should not trigger further nested link extraction to prevent unnecessary complexity
15. **Unified Content Display**: Instead of separate expandable sections for main content and nested links, combine all content into a single hierarchical text area for better UX
16. **Content Formatting**: Use clear separators (➤, ───) and indentation to show hierarchy in the unified content view
17. **AI-Powered Search**: Using Gemini API to extract search keywords from natural language questions significantly improves search relevance
18. **Keyword Extraction with Synonyms**: Including synonyms (e.g., "kids" + "children", "snacks" + "food") helps find content that uses different terminology
19. **Balancing Keyword Count**: 2-5 keywords works better than 6+ keywords - too many keywords makes search too specific and can return no results
20. **Source Citations**: Adding inline citations [1], [2], [3] to AI answers helps users verify information and builds trust
21. **Citation Format**: Include both inline citations in the answer text and a "Sources:" section at the end with clickable links
22. **Quote Stripping Bug**: Gemini API sometimes wraps extracted keywords in double quotes (e.g., `"meal preference vegetarian"`), which causes the search API to fail with 0 results. Must strip surrounding quotes from AI-generated keywords before searching.
23. **Context Building**: Comprehensive context (all results + nested links + PDFs) enables much better AI answers than single-page context
24. **API Key Management**: Use .env files for local development, environment variables for production, with proper error handling for missing keys
25. **AI Prompt Engineering**: Provide examples and clear instructions to guide AI behavior (e.g., "answer based ONLY on context", show citation format examples)

## Common Pitfalls and Fixes

### Issue 1: Missing Content Sections from CMS Extraction

**Problem:** Initial implementation only extracted content from `bodyText` arrays, missing sections that used `bodyTextWithImage` arrays or had titles in `sectionHeader`. For example, on the snacks-drinks page, only the last "Traveling transatlantic" section was extracted (518 chars), while missing "Free snacks", "Free cold beverages", "Free hot beverages", etc.

**Root Cause:** JetBlue's CMS uses multiple field types for content:
- `bodyText[]` - Standard text content
- `bodyTextWithImage[]` - Content with associated images
- `content` - Direct content fields
- `sectionHeader[].data.title` - Section titles

The initial extraction only looked for `bodyText` arrays.

**Solution:** Enhanced `fetch_jetblue_cms_content()` to recursively extract from ALL content field types:

```python
def extract_content(obj, is_section_header=False):
    if isinstance(obj, dict):
        # Extract section header titles from sectionHeader[].data.title
        if is_section_header and "data" in obj:
            section_data = obj["data"]
            if "title" in section_data and section_data["title"]:
                content_parts.append(f"<h2>{section_data['title']}</h2>")
            extract_content(section_data, is_section_header=False)
            return

        # Extract from bodyText arrays
        if "bodyText" in obj and isinstance(obj["bodyText"], list):
            for item in obj["bodyText"]:
                if "content" in item:
                    content_parts.append(item["content"])

        # Extract from bodyTextWithImage arrays
        if "bodyTextWithImage" in obj and isinstance(obj["bodyTextWithImage"], list):
            for item in obj["bodyTextWithImage"]:
                if "title" in item:
                    content_parts.append(f"<h3>{item['title']}</h3>")
                if "content" in item:
                    content_parts.append(item["content"])

        # Extract direct content fields
        if "content" in obj and isinstance(obj["content"], str):
            content_parts.append(obj["content"])
```

**Result:** Content extraction increased from 518 chars to 9,947 chars, now including all 6 major sections with their titles and content.

**Testing:** Always test with real URLs and verify all visible sections are extracted. Compare extracted content length and section count against what's visible in the browser.

### Issue 2: Search Returns 0 Results with AI-Extracted Keywords

**Problem:** When searching for "can i change my meal preference to vegal in a trip to europe", the app showed:
- "🔍 Searching for: meal preference vegetarian Europe trip"
- "No results found"

However, searching the same keywords directly on JetBlue's help page returned 5 results.

**Investigation:**
1. Added debug logging to see actual API request
2. Found that extracted keywords had quotes: `"meal preference vegetarian Europe trip"`
3. The search API URL showed: `?q=%22meal+preference+vegetarian+Europe+trip%22` (notice `%22` = URL-encoded quotes)
4. API returned 0 results with quotes, but 5 results without quotes

**Root Cause:** The Gemini API was wrapping extracted keywords in double quotes when returning them. For example:
- Input: "can i change my meal preference to vegal in a trip to europe"
- Gemini response: `"meal preference vegetarian Europe trip"` (with quotes!)
- This caused the search to look for the exact phrase in quotes, which returned 0 results

**Solution:** Added quote stripping to `extract_search_keywords()`:

```python
response = model.generate_content(prompt)
keywords = response.text.strip()

# Remove surrounding quotes if Gemini added them
if keywords.startswith('"') and keywords.endswith('"'):
    keywords = keywords[1:-1].strip()
elif keywords.startswith("'") and keywords.endswith("'"):
    keywords = keywords[1:-1].strip()
```

**Result:**
- Before fix: `"meal preference vegetarian Europe trip"` → 0 results
- After fix: `meal preference vegetarian Europe trip` → 5 results

**Testing:** Verified with multiple queries that search now works correctly:
- "can i change my meal preference to vegal in a trip to europe" → 5 results (Special Meal Menus, Mint dining, etc.)
- Other queries working as expected

**Key Learning:** When using AI to generate structured output (like keywords), always sanitize the response. LLMs often add formatting characters (quotes, markdown, etc.) that should be stripped before using the output programmatically.

## Implementation Notes

### Nested Link Extraction Algorithm

```python
def fetch_content_with_nested_links(url, max_depth=3):
    # Base case: reached max depth
    if max_depth <= 1:
        return {"text": fetch_text(url), "links": []}

    # Fetch main content
    text = fetch_readable_text(url)

    # Extract links from both HTML and CMS JSON
    html = fetch_raw_html(url)
    links = extract_links_from_html(html, url)

    # For JetBlue URLs with few links, also check CMS
    if "jetblue.com" in url and len(links) < 3:
        cms_data = fetch_cms_json(url)
        cms_links = extract_links_from_cms_json(cms_data, url)
        links.extend(cms_links)
        links = remove_duplicates(links)

    # Recursively fetch nested links (limit to 10)
    nested_data = []
    for link in links[:10]:
        nested = fetch_content_with_nested_links(
            link["url"],
            max_depth - 1
        )
        nested_data.append({
            "text": link["text"],
            "url": link["url"],
            "content": nested["text"],
            "nested_links": nested["links"]
        })

    return {"text": text, "links": nested_data}
```

### UI Rendering for Nested Structure

The nested links are rendered recursively with visual hierarchy:
- Level 0 (main page): No indentation
- Level 1: `↳ Link text` with 2-space indent
- Level 2: `↳ Link text` with 4-space indent
- Level 3: `↳ Link text` with 6-space indent

Each level has its own expandable content viewer, creating a tree-like browsing experience.

## Example Output

When searching for "transatlantic dining menus":

```
1. Core Transatlantic Dining Menus | JetBlue
   [View Content & Nested Links ▼]

   Main Content:
   [Text about transatlantic dining options...]

   Links found on this page:
   ↳ Eastbound breakfast
     [View content ▼]
     [Notice] This is a PDF file. Click the link above to view it.

   ↳ Eastbound lunch/dinner
     [View content ▼]
     [Notice] This is a PDF file. Click the link above to view it.

   ↳ See Mint menus here.
     [View content ▼]
     [Content about Mint dining menus...]

     Links found on this page:
     ↳ Mint breakfast menu
       [View content ▼]
       [Notice] This is a PDF file...

     ↳ Mint lunch/dinner menu
       [View content ▼]
       [Notice] This is a PDF file...

   ↳ See snacks & drinks.
     [View content ▼]
     [Content about snacks and drinks...]
```

## Project Files

### Core Application Files

**`app.py`** (Main application - ~850 lines)
- All functions and UI logic
- Imports and environment setup with `load_dotenv()`
- Search, content extraction, AI integration
- Streamlit UI with AI-first display
- Constants: `JETBLUE_SEARCH_URL`, `MAX_DOWNLOAD_BYTES`, `MAX_TEXT_CHARS`, `MAX_LINK_DEPTH`

**`requirements.txt`**
```
streamlit>=1.37.0
requests>=2.32.0
beautifulsoup4>=4.12.3
lxml>=5.3.0
brotli>=1.1.0
readability-lxml>=0.8.1
pypdf>=3.17.0
google-generativeai>=0.8.0
python-dotenv>=1.0.0
```

### Configuration Files

**`.env`** (API key - DO NOT COMMIT)
```
GEMINI_API_KEY=your-actual-api-key-here
```

**`.env.example`** (Template for .env)
```
GEMINI_API_KEY=your-api-key-here
```

**`.gitignore`**
```
# Environment variables
.env

# Python
__pycache__/
*.py[cod]
.venv/

# Streamlit
.streamlit/secrets.toml

# IDE
.vscode/
.idea/

# OS
.DS_Store
```

### Documentation Files

**`README.md`**
- Quick start guide
- Installation instructions with all 3 API key options
- Feature overview
- Usage examples
- Technical stack information

**`prompt-so-far.md`** (This file)
- Complete technical documentation
- Implementation details for recreating the app
- API patterns and discoveries
- All features explained with examples
- Key learnings and pitfalls

### File Structure
```
jetblue-help-page/
├── app.py                 # Main application
├── requirements.txt       # Python dependencies
├── .env                   # API key (local, not in git)
├── .env.example          # Template for .env
├── .gitignore            # Git ignore rules
├── README.md             # User documentation
├── prompt-so-far.md      # Technical documentation (this file)
└── .streamlit/           # Optional Streamlit config
    └── secrets.toml      # Alternative API key location
```

## Deployment Notes

### Local Development
1. Clone repository
2. Copy `.env.example` to `.env` and add API key
3. Run `pip install -r requirements.txt`
4. Run `streamlit run app.py`

### Production Deployment
- Use environment variables for API key (not .env file)
- Ensure `python-dotenv`, `google-generativeai` installed
- Set `GEMINI_API_KEY` environment variable in hosting platform
- Example Streamlit Cloud: Add to secrets in dashboard
- Example Heroku: `heroku config:set GEMINI_API_KEY=xxx`

### Security Considerations
- Never commit `.env` file to git (.gitignore prevents this)
- Rotate API keys if accidentally exposed
- Use read-only API keys where possible
- Rate limit API calls in production
- Monitor API usage and costs

