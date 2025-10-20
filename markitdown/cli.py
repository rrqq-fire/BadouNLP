from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Iterable, List

from .core import Options, convert_path, supported_suffixes


def _iter_files(inputs: Iterable[str], recursive: bool) -> Iterable[Path]:
    for input_item in inputs:
        p = Path(input_item)
        if p.is_dir():
            if recursive:
                for fp in p.rglob("*"):
                    if fp.is_file():
                        yield fp
            else:
                for fp in p.glob("*"):
                    if fp.is_file():
                        yield fp
        elif p.is_file():
            yield p
        else:
            # Non-existent paths are ignored but reported to stderr
            print(f"warning: path not found: {p}", file=sys.stderr)


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="markitdown",
        description="Convert documents to clean, token-efficient Markdown",
    )
    parser.add_argument("inputs", nargs="+", help="Input files and/or directories")
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        help="Directory to write .md outputs. If omitted and a single file is given, prints to stdout.",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Recurse into directories",
    )
    parser.add_argument(
        "--pdf-max-pages",
        type=int,
        default=None,
        help="Limit number of pages processed for PDFs",
    )
    parser.add_argument(
        "--csv-max-rows",
        type=int,
        default=None,
        help="Limit number of rows processed for CSV files",
    )
    parser.add_argument(
        "--encoding",
        type=str,
        default="utf-8",
        help="Default text encoding for plain files",
    )

    args = parser.parse_args(argv)

    options = Options(
        encoding=args.encoding,
        pdf_max_pages=args.pdf_max_pages,
        csv_max_rows=args.csv_max_rows,
    )

    inputs = list(_iter_files(args.inputs, recursive=args.recursive))
    if not inputs:
        print("No input files found.", file=sys.stderr)
        return 2

    # If single file and no output dir -> print to stdout
    if len(inputs) == 1 and not args.output_dir:
        result = convert_path(str(inputs[0]), options)
        sys.stdout.write(result.markdown)
        if not result.markdown.endswith("\n"):
            sys.stdout.write("\n")
        return 0

    output_dir = args.output_dir or Path.cwd() / "markitdown_out"
    output_dir.mkdir(parents=True, exist_ok=True)

    processed = 0
    for fp in inputs:
        try:
            result = convert_path(str(fp), options)
        except Exception as exc:  # noqa: BLE001 - user-facing CLI
            print(f"error: failed to convert {fp}: {exc}", file=sys.stderr)
            continue
        out_path = output_dir / (fp.stem + ".md")
        out_path.write_text(result.markdown, encoding="utf-8")
        processed += 1

    print(
        f"Converted {processed} file(s). Supported types: {', '.join(sorted(supported_suffixes()))}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
