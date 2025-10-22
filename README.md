# JetBlue Help Search with AI

An intelligent search assistant for JetBlue help content, powered by Google Gemini AI. Ask questions in natural language and get AI-generated answers based on official JetBlue documentation.

## Features

- **AI-Powered Answers**: Ask questions naturally and get intelligent responses powered by Google Gemini 2.0 Flash
- **Comprehensive Search**: Searches JetBlue's official help content
- **Nested Content Extraction**: Automatically extracts content from linked pages (up to 3 levels deep)
- **PDF Support**: Extracts and displays text from PDF documents (menus, policies, etc.)
- **Source Attribution**: View all source documents used to generate answers

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Get a Gemini API Key

1. Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy your API key

### 3. Configure API Key

You have three options to set your API key:

**Option A: .env File (Recommended)**

Create a `.env` file in the project directory:
```bash
cp .env.example .env
```

Then edit `.env` and add your API key:
```
GEMINI_API_KEY=your-api-key-here
```

**Option B: Environment Variable**
```bash
export GEMINI_API_KEY="your-api-key-here"
```

**Option C: Streamlit Secrets**

Create a file `.streamlit/secrets.toml` in your project directory:
```toml
GEMINI_API_KEY = "your-api-key-here"
```

### 4. Run the App

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`

## Usage

1. Enter your question in natural language (e.g., "do you serve goldfish crackers for kids for free?")
2. Click "Search"
3. The app will:
   - Search JetBlue's help content
   - Extract content from top results and nested links
   - Generate an AI-powered answer using all the context
   - Display the answer followed by source documents

## Example Questions

- "What snacks are available for free on flights?"
- "Can I bring my pet on the plane?"
- "How do I request a special meal?"
- "What's the baggage allowance for international flights?"
- "Do you serve goldfish crackers for kids for free?"

## How It Works

1. **Search**: Queries JetBlue's vertex-search API
2. **Content Extraction**: Fetches content from top 5 results
3. **Nested Extraction**: Follows links up to 3 levels deep
4. **PDF Extraction**: Extracts text from PDF documents
5. **AI Generation**: Passes all content to Gemini API as context
6. **Answer Display**: Shows AI-generated answer with source attribution

## Technical Stack

- **Frontend**: Streamlit
- **Search**: JetBlue vertex-search API
- **Content Extraction**: BeautifulSoup, readability-lxml, pypdf
- **CMS Integration**: JetBlue Magnolia CMS REST API
- **AI**: Google Gemini 2.0 Flash API

## Notes

- The app requires an active internet connection
- API key is required for AI-powered answers
- Content is extracted from JetBlue's official help pages
- Answers are generated based only on the extracted content
