from pathlib import Path

from backend.scanner.scanner import Scanner


def main():

    scanner = Scanner()

    result = scanner.scan(
        Path("testproject")
    )

    print("=" * 60)
    print("SCAN RESULT")
    print("=" * 60)

    print(f"Project : {result.project_root}")
    print(f"Files   : {result.total_files}")
    print()

    for file in result.files:

        print("-" * 60)
        print(f"Name      : {file.name}")
        print(f"Language  : {file.language}")
        print(f"Extension : {file.extension}")
        print(f"Size      : {file.size} bytes")
        print(f"SHA256    : {file.sha256}")
        print(f"Relative  : {file.relative_path}")
        print()


if __name__ == "__main__":
    main()