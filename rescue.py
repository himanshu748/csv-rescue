"""Fixed, deterministic CSV worker. Input is data only, never evaluated."""
import csv
import io
import json
import re
import sys

MAX_BYTES = 128 * 1024
MAX_ROWS, MAX_COLS, MAX_ISSUES = 2_000, 40, 100
EMAIL = re.compile(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", re.ASCII)
FORMULA = re.compile(r"^[=+@\-]")
NUMBER = re.compile(r"^[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)$", re.ASCII)


class CsvError(ValueError):
    pass


def make_csv(rows):
    out = io.StringIO(newline="")
    csv.writer(out).writerows(rows)
    return out.getvalue()


def rescue(data):
    if len(data) > MAX_BYTES:
        raise CsvError("This file exceeds the 128 KB limit.")
    try:
        content = data.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise CsvError("Save the spreadsheet as UTF-8 CSV and try again.") from e
    if "\x00" in content:
        raise CsvError("This file contains null characters. Export it again as UTF-8 CSV.")
    reader = csv.reader(io.StringIO(content, newline=""), strict=True)
    issues, total_issues = [], 0

    def issue(row, kind, detail):
        nonlocal total_issues
        total_issues += 1
        if len(issues) < MAX_ISSUES:
            issues.append({"row": row, "kind": kind, "detail": detail})

    def neutralize(cell):
        return "'" + cell if FORMULA.match(cell) and not NUMBER.fullmatch(cell) else cell

    try:
        original = next(reader, None)
        if not original:
            raise CsvError("Add a header row and at least one data row.")
        if len(original) > MAX_COLS:
            raise CsvError("This export has more than 40 columns.")
        labels, used = [], set()
        email_index = None
        for n, col in enumerate(original, 1):
            base = col.strip() or f"column_{n}"
            if base.casefold() in ("email", "email address", "e-mail") and email_index is None:
                email_index = n - 1
            name, suffix = neutralize(base), 2
            while name.casefold() in used:
                name = neutralize(f"{base}_{suffix}")
                suffix += 1
            used.add(name.casefold())
            labels.append(name)
            if name != col:
                issue(1, "Header cleaned", f"Column {n} was trimmed, named, deduplicated or escaped.")

        clean, quarantine, seen = [labels], [["_line", "_reason", "_original_row_json"]], set()
        data_rows, repaired, duplicates = 0, 0, 0
        for row in reader:
            lineno = reader.line_num
            data_rows += 1
            if data_rows > MAX_ROWS:
                raise CsvError("This export has more than 2,000 data rows.")
            if not any(cell.strip() for cell in row):
                issue(lineno, "Blank row", "Removed an empty row.")
                continue
            if len(row) != len(labels):
                issue(lineno, "Wrong column count", f"Expected {len(labels)}, found {len(row)}. Kept for review.")
                quarantine.append([lineno, "Wrong column count", json.dumps(row, ensure_ascii=False)])
                continue
            sanitized = [v.strip() for v in row]
            if email_index is not None:
                email = sanitized[email_index]
                if not EMAIL.fullmatch(email):
                    reason = "Missing email" if not email else "Malformed email"
                    issue(lineno, reason, "Kept for review. No address was invented.")
                    quarantine.append([lineno, reason, json.dumps(row, ensure_ascii=False)])
                    continue
                # Preserve case in the local part. DNS names are case-insensitive.
                local, domain = email.rsplit("@", 1)
                sanitized[email_index] = f"{local}@{domain.lower()}"

            key = tuple(sanitized)
            if key in seen:
                duplicates += 1
                issue(lineno, "Duplicate row", "Removed an exact duplicate after normalization.")
                continue
            seen.add(key)
            if sanitized != row:
                repaired += 1
                issue(lineno, "Values normalized", "Trimmed surrounding spaces or normalized the email domain.")
            escaped = [neutralize(cell) for cell in sanitized]
            if escaped != sanitized:
                issue(lineno, "Formula escaped", "Prefixed formula-like text with a literal apostrophe.")
            clean.append(escaped)
    except csv.Error as e:
        raise CsvError(f"Malformed CSV near line {reader.line_num}. Check quotes and delimiters.") from e
    if data_rows == 0:
        raise CsvError("This CSV has headers but no data rows.")
    return {
        "counts": {"input": data_rows, "ready": len(clean) - 1, "review": len(quarantine) - 1,
                   "duplicates": duplicates, "repaired": repaired, "issues": total_issues},
        "issues": issues, "cleanCsv": make_csv(clean), "reviewCsv": make_csv(quarantine),
    }


if __name__ == "__main__":
    try:
        if sys.argv[1] == "-":
            source = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with open(sys.argv[1], "rb") as handle:
                source = handle.read(MAX_BYTES + 1)
        print(json.dumps({"result": rescue(source)}, ensure_ascii=True))
    except CsvError as err:
        print(json.dumps({"error": str(err)}))
