# app/main.py  — TEMPORARY: full pipeline (ingest -> parse -> match)
from app.reader.extractor import extract_text
from app.services.cv_parser import parse_cv
from app.services.job_parser import parse_job
from app.services.matcher import match


def main():
    cv_text = extract_text("samples/sample_cv.txt")
    job_text = extract_text("samples/sample_job.txt")

    print("Parsing CV...")
    cv = parse_cv(cv_text)
    print("Parsing job...")
    job = parse_job(job_text)
    print("Matching...\n")
    result = match(cv, job)

    print(result.model_dump_json(indent=2))
    print(f"\n>>> MATCH: {result.match_percentage}%")


if __name__ == "__main__":
    main()