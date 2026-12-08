import json

from dotenv import load_dotenv

load_dotenv()

from app.agent.graph import investigation_graph


def main():

    print("=" * 55)
    print("          OPSPILOT AI INCIDENT INVESTIGATION")
    print("=" * 55)

    test_alert = {
        "alertname": "HighHTTP500Errors",
        "status": "firing",
        "labels": {
            "severity": "warning",
            "service": "sample-app",
            "path": "/simulate-error",
        },
        "annotations": {
            "summary": "High HTTP 500 errors detected",
            "description": (
                "At least three HTTP 500 errors "
                "were generated within five minutes."
            ),
        },
    }

    result = investigation_graph.invoke({
        "alert": test_alert,
    })

    print("\n" + "=" * 55)
    print("             INCIDENT INVESTIGATION REPORT")
    print("=" * 55)

    print(
        json.dumps(
            result["report"],
            indent=4,
        )
    )

    print("\nVALIDATION STATUS:")
    print(result["validation_status"])

    print("\nPROMETHEUS EVIDENCE:")
    for name, data in result["prometheus_evidence"].items():
        result_count = len(data.get("result", []))
        print(f"{name}: {result_count} result(s)")

    print("\nLOKI LOG RECORDS:")
    print(len(result["loki_logs"]))

    print("\nINVESTIGATION COMPLETED.")


if __name__ == "__main__":
    main()
