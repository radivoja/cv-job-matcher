from app.reader.extractor import extract_text


def main():
    # Point this at a real file you've created in the project root.
    test_file = "sample_cv.txt"

    print(f"=== Extracting from: {test_file} ===")
    try:
        text = extract_text(test_file)
        print(f"Success — got {len(text)} characters:\n")
        print(text)
    except FileNotFoundError as e:
        print("File not found:", e)
    except ValueError as e:
        print("Empty file:", e)
    except Exception as e:
        print("Unsupported type:", e)


    # Optional: prove the guard rejects an unsupported type.
    print("\n=== Unsupported-type check (an error here means it's working) ===")
    try:
        extract_text("notes.md")
    except Exception as e:
        print("Caught as expected:", e)
    except FileNotFoundError:
        print("(Create a file called notes.md to see the type check; skipped.)")


if __name__ == "__main__":
    main()