"""Read soil measurements locally without retaining the original report."""
import asyncio
from collections import defaultdict
from io import BytesIO
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unicodedata import normalize

from fastapi import HTTPException, Request
from starlette.concurrency import run_in_threadpool

LIMIT = 8 * 1024 * 1024
MAX_PAGES = 3
FIELDS = {
    "ph": r"(?:soil\s+)?p\s*\.?\s*h|soil reaction",
    "n": r"nitrogen|n",
    "p": r"phosphor(?:us|ous)|p|p2o5",
    "k": r"potassium|potash|k|k2o",
    "ec": r"electrical conduct(?:ivity|ance)|e\.?c\.?",
    "oc": r"organic carbon|o\.?c\.?|soc",
    "s": r"sul(?:ph|f)ur|s",
    "ca": r"calcium|ca",
    "mg": r"magnesium|mg",
    "cec": r"cation exchange capacity|c\.?e\.?c\.?",
    "zn": r"zinc|zn",
    "fe": r"iron|fe",
    "mn": r"manganese|mn",
    "cu": r"copper|cu",
    "b": r"boron|b",
    "mo": r"molybdenum|mo",
}
UNITS = {
    "kg/ha": r"kg\s*(?:/\s*ha|ha\s*\^?\s*-\s*1)",
    "mg/kg": r"mg\s*(?:/\s*kg|kg\s*\^?\s*-\s*1)",
    "ppm": r"ppm",
    "%": r"%|percent",
    "dS/m": r"d\s*s\s*(?:/\s*m|m\s*\^?\s*-\s*1)",
    "mS/cm": r"m\s*s\s*(?:/\s*cm|cm\s*\^?\s*-\s*1)",
    "cmol(+)/kg": r"cmol\s*(?:\(\s*\+\s*\)|c|\+)?\s*(?:/\s*kg|kg\s*\^?\s*-\s*1)",
    "meq/100g": r"meq\s*/\s*100\s*g",
    "pH": r"ph(?:\s+units?)?",
}
UNIT_PATTERN = "|".join(f"(?:{pattern})" for pattern in UNITS.values())
NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+"
LABEL_PATTERNS = {
    key: re.compile(
        rf"^(?:\d+[.)]\s+)?(?:(?:soil\s+)?(?:available|extractable|exchangeable)\s+)?"
        rf"(?:{label})(?=\s|[:=(]|$)(?:\s*\(\s*(?:{key}|P2O5|K2O)\s*\))?",
        re.I,
    )
    for key, label in sorted(FIELDS.items(), key=lambda field: len(field[0]), reverse=True)
}
VALUE_PATTERN = re.compile(
    rf"^[\s:=|\[\]]*(?:\(?\s*(?P<before>{UNIT_PATTERN})\s*\)?[\s:=|]+)?"
    rf"(?P<qualifier>[<>≤≥~])?\s*(?P<value>{NUMBER})(?![\d.,])"
    rf"(?:\s*\(?\s*(?P<after>{UNIT_PATTERN})(?![A-Za-z])\s*\)?)?",
    re.I,
)


class ReportError(ValueError):
    """An error that can be explained to the farmer."""


def clean(value):
    return normalize("NFKC", value or "").replace("−", "-").replace("–", "-").strip()


def unit_of(token):
    return next((unit for unit, pattern in UNITS.items() if re.fullmatch(pattern, token, re.I)), None)


def measurement(label, result=None, column_unit=None):
    """Read a labelled row or a separate parameter, result and unit cell."""
    label = clean(label)
    for key, pattern in LABEL_PATTERNS.items():
        match = pattern.match(label)
        if match:
            break
    else:
        return None
    remainder = label[match.end():].strip()
    data = remainder if result is None else f"{remainder} {clean(result)}"
    reading = VALUE_PATTERN.match(data)
    if reading is None:
        return None
    # A hyphen or slash immediately after the number typically denotes a range or date.
    if re.match(r"\s*[-/]\s*\d", data[reading.end():]):
        return None
    value = float(reading["value"].replace(",", ""))
    if value > (14 if key == "ph" else 100000):
        return None

    raw_unit = clean(column_unit) or reading["after"] or reading["before"] or ""
    unit = unit_of(raw_unit)
    if key == "ph" and not raw_unit:
        unit = "pH"
    # Oxide-equivalent measurements can use kg/ha too. They have a different basis.
    oxide = re.search(r"\b(?:P2O5|K2O)\b", f"{label} {data} {raw_unit}", re.I)
    warning = None
    if reading["qualifier"]:
        warning = "The report gives a qualified value. Verify it with the laboratory."
    elif oxide:
        warning = f"The report uses {oxide[0].upper()} rather than elemental nutrients."
    elif not unit:
        warning = f"Unit could not be identified ({raw_unit})." if raw_unit else "Unit missing from the report."
    wrong_unit = unit and ((key == "ph") != (unit == "pH"))
    if wrong_unit:
        unit, warning = None, "The reported unit does not match this parameter."
    return key, {
        "value": value,
        "unit": unit,
        "reported_unit": raw_unit or None,
        "warning": warning,
        "screening_excluded": bool(oxide or reading["qualifier"]),
    }


def text_measurements(text):
    for line in text.splitlines():
        hit = measurement(line)
        if hit:
            yield hit


def table_measurements(rows):
    """Read measured-results columns only, never reference ranges or checklists."""
    if not rows:
        return
    for head, row in enumerate(rows):
        headers = [re.sub(r"[^a-z]+", " ", clean(cell).casefold()).strip() for cell in row]
        label = next((i for i, text in enumerate(headers)
                      if text in {"parameter", "parameters", "test parameter", "soil parameter", "nutrient", "test"}), None)
        result = next((i for i, text in enumerate(headers)
                       if text in {"result", "results", "value", "observed value", "measured value", "test result"}), None)
        if label is not None and result is not None:
            break
    else:
        return
    unit = next((i for i, text in enumerate(headers) if text in {"unit", "units"}), None)
    for row in rows[head + 1:]:
        if len(row) <= max(label, result) or not clean(row[result]):
            continue
        hit = measurement(row[label], row[result], row[unit] if unit is not None and unit < len(row) else None)
        if hit:
            yield hit


def resolve(observations):
    grouped = defaultdict(list)
    for key, reading in observations:
        grouped[key].append(reading)
    result = {}
    for key, options in grouped.items():
        values = {item["value"] for item in options}
        units = {item["unit"] for item in options if item["unit"]}
        if len(values) > 1:
            result[key] = {"value": None, "unit": None, "reported_unit": None,
                           "warning": "Several values were found. Enter the result for your sample.",
                           "screening_excluded": any(item["screening_excluded"] for item in options)}
        else:
            item = max(options, key=lambda option: (option["screening_excluded"], bool(option["unit"]))).copy()
            if len(units) > 1:
                item.update(unit=None, warning="Several units were found. Select the unit shown beside this result.")
            result[key] = item
    return result


def ocr_image(image):
    from PIL import ImageOps

    with TemporaryDirectory() as folder:
        path = Path(folder) / "soil-report.png"
        image = ImageOps.exif_transpose(image).convert("RGB")
        image.thumbnail((2400, 2400))
        image.save(path)
        try:
            return asyncio.run(asyncio.wait_for(recognize(path), timeout=20))
        except ImportError as error:
            raise ReportError("Local OCR is unavailable. Install the Windows OCR dependencies or use a text PDF.") from error
        except TimeoutError as error:
            raise ReportError("OCR timed out. Try a clearer or smaller scan.") from error
        except (OSError, RuntimeError) as error:
            raise ReportError("Windows OCR could not read this image. Check the installed OCR language and try a clear scan.") from error


async def recognize(path):
    from winrt.windows.graphics.imaging import BitmapDecoder
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage import StorageFile

    engine = OcrEngine.try_create_from_user_profile_languages()
    if engine is None:
        raise ReportError("No Windows OCR language is available. Install the language used in your report.")
    file = await StorageFile.get_file_from_path_async(str(path))
    with await file.open_read_async() as stream:
        decoder = await BitmapDecoder.create_async(stream)
        with await decoder.get_software_bitmap_async() as bitmap:
            result = await engine.recognize_async(bitmap)
            return "\n".join(line.text for line in result.lines)


def pdf_readings(body):
    import pdfplumber
    from pdfminer.pdfdocument import PDFPasswordIncorrect
    from pdfplumber.utils.exceptions import PdfminerException

    observations, scans, has_text = [], [], False
    try:
        with pdfplumber.open(BytesIO(body)) as pdf:
            if not pdf.pages:
                raise ReportError("The PDF has no pages.")
            for index, page in enumerate(pdf.pages[:MAX_PAGES]):
                if not page.chars:
                    scans.append(index)
                    continue
                has_text = True
                tables = page.find_tables()
                for table in tables:
                    observations.extend(table_measurements(table.extract()))
                # Do not read numbers from non-result tables such as ranges or examples.
                boxes = [table.bbox for table in tables]

                def outside_tables(obj):
                    return obj.get("object_type") == "char" and not any(
                        x0 <= obj["x0"] <= x1 and top <= obj["top"] <= bottom
                        for x0, top, x1, bottom in boxes
                    )

                text_page = page.filter(outside_tables) if boxes else page
                observations.extend(text_measurements(text_page.extract_text() or ""))
    except PDFPasswordIncorrect as error:
        raise ReportError("This PDF is password protected. Upload an unlocked copy.") from error
    except PdfminerException as error:
        underlying = error.__cause__ or (error.args[0] if error.args else None)
        if isinstance(underlying, PDFPasswordIncorrect):
            raise ReportError("This PDF is password protected. Upload an unlocked copy.") from error
        raise ReportError("This PDF is damaged or has an invalid structure.") from error
    except (OSError, TypeError, IndexError) as error:
        raise ReportError("This PDF is damaged or has an invalid structure.") from error

    if scans:
        import pypdfium2
        try:
            with pypdfium2.PdfDocument(body) as pdf:
                for index in scans:
                    page = pdf[index]
                    try:
                        if next(page.get_objects(), None) is None:
                            continue
                        bitmap = page.render(scale=min(1.75, 2400 / max(page.get_size())))
                        try:
                            observations.extend(text_measurements(ocr_image(bitmap.to_pil())))
                            has_text = True
                        finally:
                            bitmap.close()
                    finally:
                        page.close()
        except pypdfium2.PdfiumError as error:
            raise ReportError("The scanned PDF could not be rendered.") from error
    if not has_text:
        raise ReportError("The PDF is empty. Upload a report with text or scanned content.")
    return resolve(observations)


def read_report(body, content_type=""):
    from PIL import Image, UnidentifiedImageError

    if not body:
        raise ReportError("The report file is empty.")
    if b"%PDF-" in body[:1024]:
        return pdf_readings(body)
    if "application/pdf" in content_type.lower():
        raise ReportError("This file is not a valid PDF.")
    try:
        with Image.open(BytesIO(body)) as image:
            if image.format not in {"PNG", "JPEG", "WEBP"}:
                raise ReportError("Choose a PDF, PNG, JPEG or WebP file.")
            if image.width * image.height > 25_000_000:
                raise ReportError("The image is too large to process. Resize it below 25 megapixels.")
            return resolve(text_measurements(ocr_image(image)))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ReportError("The report is not a readable PDF or supported image.") from error


async def import_report(request: Request):
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > LIMIT:
            raise HTTPException(413, "The report exceeds the 8 MB upload limit.")
        body.extend(chunk)
    try:
        readings = await run_in_threadpool(read_report, bytes(body), request.headers.get("content-type", ""))
    except ReportError as error:
        raise HTTPException(422, str(error)) from error
    except ImportError as error:
        raise HTTPException(503, "Report extraction dependencies are missing. Install the application requirements.") from error
    if not readings:
        raise HTTPException(422, "No supported soil measurements could be identified. Try a clearer report or enter them manually.")
    return {"readings": readings, "missing": [key for key in FIELDS if key not in readings]}
