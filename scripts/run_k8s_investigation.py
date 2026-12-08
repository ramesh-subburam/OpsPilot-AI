import json

from dotenv import load_dotenv
from app.agent.graph import investigation_graph


def main():

    load_dotenv()

    alert = {
        "alertname": "KubernetesPodCrashLoop",
        "status": "firing",
        "labels": {
            "severity": "critical",
            "service": "opspilot-crash-demo",
            "namespace": "opspilot-lab",
        },
        "annotations": {
            "summary": "Kubernetes container repeatedly restarting",
            "description": (
                "The sample workload has a CrashLoopBackOff condition."
            ),
        },
    }

    print("=" * 60)
    print("       OPSPILOT KUBERNETES INCIDENT INVESTIGATION")
    print("=" * 60)

    result = investigation_graph.invoke({
        "alert": alert,
    })

    print("\nGEMINI INVESTIGATION REPORT")
    print(json.dumps(result["report"], indent=4))

    print("\nEVIDENCE SUMMARY")

    print(
        "Prometheus results:",
        sum(
            len(item.get("result", []))
            for item in result.get(
                "prometheus_evidence", {}
            ).values()
            if isinstance(item, dict)
        ),
    )

    print(
        "Loki logs:",
        len(result.get("loki_logs", [])),
    )

    k8s = result.get("kubernetes_evidence", {})

    print(
        "Kubernetes collection:",
        k8s.get("collection_status"),
    )

    print(
        "Kubernetes pods:",
        len(k8s.get("pods", [])),
    )

    print(
        "Kubernetes events:",
        len(k8s.get("events", [])),
    )

    print(
        "\nVALIDATION STATUS:",
        result["validation_status"],
    )

    print("\nINVESTIGATION COMPLETE.")


if __name__ == "__main__":
    main()
