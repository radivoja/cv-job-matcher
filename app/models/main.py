# app/main.py  — TEMPORARY manual test; will be replaced by the FastAPI app
import json

from app.models.common import Seniority
from app.models.cv import CVProfile, WorkExperience, Education
from app.models.job import JobPosting, EducationRequirement
from app.models.match import MatchResult


def main():
    # 1) Hand CV structure
    cv = CVProfile(
        full_name="Emily Carter",
        headline="Senior AI / LLM Engineer",
        total_years_experience=6.0,
        seniority=Seniority.SENIOR,
        skills=["Python", "FastAPI", "Pydantic", "OpenAI API", "RAG", "pgvector"],
        work_experience=[
            WorkExperience(
                title="AI Engineer",
                company="Acme AI",
                start_date="2021",
                end_date="Present",
                description="Built LLM harnesses with structured extraction.",
                skills_used=["Python", "FastAPI", "OpenAI API"],
            ),
        ],
        education=[
            Education(degree="MSc", field_of_study="Computer Science",
                      institution="University of Manchester", year="2018"),
        ],
        languages=["English"],
    )
    print("=== CVProfile ===")
    print(cv.model_dump_json(indent=2))

    # 2) Hand job structure
    job = JobPosting(
        job_title="LLM Application Engineer",
        company="Globex AI",
        seniority=Seniority.SENIOR,
        min_years_experience=4.0,
        skills=["Python", "FastAPI", "LangChain", "vector databases"],
        responsibilities=["Design and ship LLM-powered features"],
        education_requirements=[
            EducationRequirement(degree="BSc", field_of_study="Computer Science"),
        ],
        languages_required=["English"],
    )
    print("\n=== JobPosting ===")
    print(job.model_dump_json(indent=2))

    # 3) A result object
    result = MatchResult(
        match_percentage=78,
        justification="Strong Python and FastAPI overlap; missing LangChain.",
        matched_skills=["Python", "FastAPI"],
        missing_skills=["LangChain"],
    )
    print("\n=== MatchResult ===")
    print(result.model_dump_json(indent=2))

    # 4) Validation
    print("\n=== Validation check (an error here means it's working) ===")
    try:
        MatchResult(match_percentage=150, justification="out of range")
    except Exception as e:
        print("Caught as expected:\n", e)

    # 5) The JSON schema OpenAI will receive later for extraction
    print("\n=== CVProfile JSON schema (this drives OpenAI structured output later) ===")
    print(json.dumps(CVProfile.model_json_schema(), indent=2))


if __name__ == "__main__":
    main()