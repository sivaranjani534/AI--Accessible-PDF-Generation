"""
docx_converter.py
------------------
Converts an uploaded .docx into clean HTML using mammoth, and pulls out
the images and hyperlinks so the AI-suggestion step and the review step
can work with them individually.

Images are embedded as base64 data-URIs, so no extra image files need
to be managed on disk.
"""

import base64
from bs4 import BeautifulSoup
import mammoth


def convert_docx_to_html(docx_path):
    """Return the raw HTML body produced from the .docx file."""
    with open(docx_path, "rb") as f:
        result = mammoth.convert_to_html(
            f,
            convert_image=mammoth.images.img_element(_image_to_data_uri),
        )
    return result.value  # ignore result.messages (mammoth warnings) for now


def _image_to_data_uri(image):
    with image.open() as image_bytes:
        encoded = base64.b64encode(image_bytes.read()).decode("ascii")
    content_type = image.content_type or "image/png"
    return {"src": f"data:{content_type};base64,{encoded}"}


def extract_images_and_links(html):
    """
    Parse the HTML and return:
      - list of image dicts: {index, data_uri}
      - list of link dicts:  {index, href, text}
    """
    soup = BeautifulSoup(html, "html.parser")

    images = []
    for i, img in enumerate(soup.find_all("img")):
        images.append({"index": i, "data_uri": img.get("src", "")})

    links = []
    for i, a in enumerate(soup.find_all("a")):
        href = a.get("href", "")
        text = a.get_text(strip=True)
        if href:
            links.append({"index": i, "href": href, "text": text})

    return images, links


def apply_alt_text_and_link_text(html, alt_text_map, link_text_map):
    """
    alt_text_map: {image_index: final_alt_text}
    link_text_map: {link_index: final_text}
    Returns updated HTML with alt="" attributes on <img> tags and
    rewritten link text on <a> tags.
    """
    soup = BeautifulSoup(html, "html.parser")

    for i, img in enumerate(soup.find_all("img")):
        if i in alt_text_map:
            img["alt"] = alt_text_map[i]
        img["role"] = "img"

    for i, a in enumerate(soup.find_all("a")):
        if a.get("href") and i in link_text_map and link_text_map[i]:
            a.string = link_text_map[i]

    return str(soup)
