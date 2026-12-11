import os

FILE_PATH = "All Recorded Traffic.txt"  # <-- change this to your file

def guess_delimiter(sample_line):
    candidates = {"\t": sample_line.count("\t"),
                  ",": sample_line.count(","),
                  "|": sample_line.count("|")}
    best = max(candidates, key=candidates.get)
    return best, candidates

def looks_like_header(line, delimiter):
    fields = line.strip().split(delimiter)
    # crude check: if most fields are non-numeric, it's probably a header
    numeric_count = sum(1 for f in fields if f.replace(".", "", 1).replace("-", "", 1).isdigit())
    return numeric_count < len(fields) / 2

def examine(path):
    if not os.path.exists(path):
        print(f"File not found: {path}")
        return

    size_bytes = os.path.getsize(path)
    size_mb = size_bytes / (1024 * 1024)

    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()

    total_lines = len(lines)
    first_line = lines[0]
    last_line = lines[-1]

    delimiter, counts = guess_delimiter(first_line)
    header_present = looks_like_header(first_line, delimiter)

    # Check field-count consistency across a sample of lines
    sample_size = min(200, total_lines)
    field_counts = [len(line.strip().split(delimiter)) for line in lines[:sample_size]]
    consistent = len(set(field_counts)) == 1

    print("=" * 60)
    print(f"FILE: {path}")
    print("=" * 60)
    print(f"File size:            {size_mb:.2f} MB")
    print(f"Total lines/records:  {total_lines:,}")
    print(f"Detected delimiter:   {repr(delimiter)}  (counts tried: {counts})")
    print(f"Header row present:   {header_present}  (best guess — verify manually)")
    print(f"Fields per line:      {field_counts[0]} (checked first {sample_size} lines)")
    print(f"Consistent field count across sample: {consistent}")
    if not consistent:
        print("  -> WARNING: some lines have a different number of fields.")
        print("     This usually means embedded delimiters, missing values,")
        print("     or a genuinely inconsistent export. Investigate before cleaning.")
    print()
    print("First line (raw):")
    print(" ", repr(first_line))
    print()
    print("Last line (raw):")
    print(" ", repr(last_line))
    print("=" * 60)

if __name__ == "__main__":
    examine(FILE_PATH)
