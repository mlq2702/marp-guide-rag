import argparse
from getpass import getpass
import hashlib
import json
import subprocess
import time
from pathlib import Path

import requests


CATALOGUE_PATH = Path(
    "tests/evaluation/final_catalogue.json"
)

CHAT_URL = "http://127.0.0.1:8002/chat"

FALLBACK = (
    "I couldn't find sufficient evidence in the MARP sources "
    "to answer this question."
)


def citation_key(citation):
    return (
        citation["title"],
        citation["page_number"],
        citation["url"]
    )


def evaluate_question(question, session):
    result = {
        "id": question["id"],
        "question": question["question"],
        "answerable": question["answerable"],
        "expected_answer": question["expected_answer"],
        "expected_evidence": question["expected_evidence"]
    }

    start = time.perf_counter()

    try:
        response = session.post(
            CHAT_URL,
            json={"message": question["question"]},
            timeout=150
        )

        result["status_code"] = response.status_code
        response.raise_for_status()

        data = response.json()

        result["answer"] = data["answer"]
        result["citations"] = data["citations"]

        expected = {
            citation_key(citation)
            for citation in question["expected_evidence"]
        }

        actual = {
            citation_key(citation)
            for citation in data["citations"]
        }

        if question["answerable"]:
            result["expected_citations_found"] = len(
                expected & actual
            )

            result["expected_citations_total"] = len(expected)

            result["all_expected_citations_found"] = (
                expected.issubset(actual)
            )

            result["additional_citations"] = [
                citation
                for citation in data["citations"]
                if citation_key(citation) not in expected
            ]

        else:
            result["fallback_passed"] = (
                data["answer"] == FALLBACK
                and not data["citations"]
            )

    except (
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError
    ) as error:
        result["error"] = type(error).__name__

    finally:
        result["response_time_seconds"] = round(
            time.perf_counter() - start, 2
        )

    return result


def summarise(results):
    answerable = [
        result for result in results
        if result["answerable"]
    ]

    unanswerable = [
        result for result in results
        if not result["answerable"]
    ]

    return {
        "questions_processed": len(results),
        "successful_requests": sum(
            "error" not in result for result in results
        ),
        "failed_requests": sum(
            "error" in result for result in results
        ),
        "exact_citation_matches": sum(
            result.get("all_expected_citations_found", False)
            for result in answerable
        ),
        "answerable_questions_processed": len(answerable),
        "fallback_passed": sum(
            result.get("fallback_passed", False)
            for result in unanswerable
        ),
        "unanswerable_questions_processed": len(unanswerable)
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--output", required=True, type=Path
    )

    args = parser.parse_args()

    email = input("Account email: ").strip()
    password = getpass("Account password: ")

    with requests.Session() as session:
        response = session.post(
            CHAT_URL.rsplit("/", 1)[0] + "/auth/login",
            json={"email": email, "password": password},
            timeout=30
        )
        response.raise_for_status()

        print("Authentication successful")

        try:
            run_evaluation(args, session)
        finally:
            session.post(
                CHAT_URL.rsplit("/", 1)[0] + "/auth/logout",
                timeout=30
            ).raise_for_status()


def run_evaluation(args, session):
    catalogue_bytes = CATALOGUE_PATH.read_bytes()
    catalogue = json.loads(catalogue_bytes)

    report = {
        "catalogue_sha256": hashlib.sha256(
            catalogue_bytes
        ).hexdigest(),
        "corpus_sha256": catalogue["corpus_sha256"],
        "git_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            text=True
        ).strip(),
        "chat_url": CHAT_URL,
        "results": []
    }

    #prevent accidental replacement of previous results
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2)

    for question in catalogue["questions"]:
        print(
            f"\n--- {question['id']} ---",
            flush=True
        )

        result = evaluate_question(question, session)
        report["results"].append(result)

        report["summary"] = summarise(
            report["results"]
        )

        #preserve partial results after every request
        temporary = args.output.with_suffix(".tmp")

        temporary.write_text(
            json.dumps(report, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

        temporary.replace(args.output)

        print(json.dumps(
            result, indent=2, ensure_ascii=True
        ), flush=True)

    print("\n--- EVALUATION SUMMARY ---")
    print(json.dumps(report["summary"], indent=2))
    print("\nResults saved to:", args.output)


if __name__ == "__main__":
    main()
