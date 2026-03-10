import asyncio
import aiohttp
from io import BytesIO
from bs4 import BeautifulSoup
from backend.config import Config


class WebScraper:
    def __init__(self, max_concurrent=5):
        self.max_concurrent = max_concurrent

    # ── Content-Type Detection ──────────────────────────────────────────

    def _detect_content_type(self, url, content_type_header):
        """Detect document type from Content-Type header with URL extension fallback."""
        content_type = content_type_header.lower() if content_type_header else ""
        url_lower = url.lower().split("?")[0]  # strip query params

        if "application/pdf" in content_type or url_lower.endswith(".pdf"):
            return "pdf"
        elif (
            "application/vnd.openxmlformats-officedocument.wordprocessingml" in content_type
            or url_lower.endswith(".docx")
        ):
            return "docx"
        else:
            return "html"

    # ── Extractors ──────────────────────────────────────────────────────

    def extract_html(self, html_text):
        """Extract text from HTML pages (existing behavior)."""
        soup = BeautifulSoup(html_text, "html.parser")

        # Remove script/style elements that pollute text
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        paragraphs = [p.get_text(strip=True) for p in soup.find_all("p")]
        return "\n".join(p for p in paragraphs if p)

    def extract_pdf(self, content_bytes):
        """
        Extract text from PDF bytes.
        - Page limit applied from Config.PDF_MAX_PAGES
        - Falls back to OCR (pytesseract) for scanned/image-based PDFs
        """
        import pdfplumber

        text_pages = []
        max_pages = Config.PDF_MAX_PAGES

        try:
            with pdfplumber.open(BytesIO(content_bytes)) as pdf:
                for i, page in enumerate(pdf.pages):
                    if i >= max_pages:
                        text_pages.append(f"\n[... Truncated: only first {max_pages} pages extracted ...]")
                        break

                    page_text = page.extract_text()

                    if page_text and page_text.strip():
                        text_pages.append(page_text)
                    else:
                        # Page has no selectable text — attempt OCR
                        ocr_text = self._ocr_page(page)
                        if ocr_text:
                            text_pages.append(ocr_text)

        except Exception as e:
            print(f"\nPDF extraction error: {e}")
            return None

        return "\n\n".join(text_pages) if text_pages else None

    def _ocr_page(self, page):
        """
        OCR fallback for scanned PDF pages using pytesseract.
        Returns None gracefully if pytesseract or Tesseract binary is not installed.
        """
        try:
            import os
            import pytesseract
            from PIL import Image

            # Set Tesseract binary path from config
            tesseract_path = Config.TESSERACT_PATH
            if not os.path.exists(tesseract_path):
                # Tesseract not installed — skip OCR silently
                return None
            pytesseract.pytesseract.tesseract_cmd = tesseract_path

            # Convert PDF page to image
            page_image = page.to_image(resolution=200)
            pil_image = page_image.original

            ocr_text = pytesseract.image_to_string(pil_image)
            return ocr_text.strip() if ocr_text.strip() else None

        except ImportError:
            # pytesseract not installed — skip OCR silently
            return None
        except Exception as e:
            print(f"\nOCR fallback failed: {e}")
            return None

    def extract_docx(self, content_bytes):
        """Extract text from DOCX bytes."""
        from docx import Document

        try:
            doc = Document(BytesIO(content_bytes))
            paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
            return "\n".join(paragraphs) if paragraphs else None

        except Exception as e:
            print(f"\nDOCX extraction error: {e}")
            return None

    # ── Async Fetching ──────────────────────────────────────────────────

    async def fetch_url(self, session, url, semaphore):
        """Fetch a single URL asynchronously with smart content-type routing."""
        async with semaphore:
            try:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as response:
                    response.raise_for_status()

                    content_type_header = response.headers.get("Content-Type", "")
                    doc_type = self._detect_content_type(url, content_type_header)

                    if doc_type == "pdf":
                        raw_bytes = await response.read()
                        # Run sync PDF extraction in a thread to avoid blocking the event loop
                        text = await asyncio.to_thread(self.extract_pdf, raw_bytes)
                        print(f"\n📄 PDF extracted: {url}")
                        return url, text

                    elif doc_type == "docx":
                        raw_bytes = await response.read()
                        text = await asyncio.to_thread(self.extract_docx, raw_bytes)
                        print(f"\n📝 DOCX extracted: {url}")
                        return url, text

                    else:
                        html = await response.text()
                        text = self.extract_html(html)
                        return url, text

            except aiohttp.ClientResponseError as http_err:
                print(f"\nHTTP error occurred for URL {url}: {http_err}")
            except asyncio.TimeoutError:
                print(f"\nTimeout error for URL {url}")
            except Exception as req_err:
                print(f"\nRequest error occurred for URL {url}: {req_err}")
            return url, None

    async def scrape_async(self, urls):
        """Scrape all URLs concurrently using aiohttp."""
        semaphore = asyncio.Semaphore(self.max_concurrent)

        async with aiohttp.ClientSession() as session:
            tasks = [self.fetch_url(session, url, semaphore) for url in urls]
            results = await asyncio.gather(*tasks, return_exceptions=True)

        scraped = {}
        for result in results:
            if isinstance(result, Exception):
                print(f"\nUnexpected error during scraping: {result}")
                continue
            url, content = result
            scraped[url] = content if content else "Failed to fetch content. See error logs for details."

        return scraped

    def scrape(self, urls):
        """Sync wrapper for the async scrape method."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # Streamlit runs its own event loop — use nest_asyncio to allow nesting
                import nest_asyncio
                nest_asyncio.apply()
                return loop.run_until_complete(self.scrape_async(urls))
            else:
                return asyncio.run(self.scrape_async(urls))
        except RuntimeError:
            return asyncio.run(self.scrape_async(urls))