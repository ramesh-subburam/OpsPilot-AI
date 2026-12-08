import json

from dotenv import load_dotenv
from app.tools.kubernetes import collect_kubernetes_evidence


def main():

    load_dotenv()

    print("=" * 55)
    print("       OPSPILOT KUBERNETES INVESTIGATOR")
    print("=" * 55)

    evidence = collect_kubernetes_evidence()

    print("\nCOLLECTION STATUS:")
    print(evidence["collection_status"])

    print("\nPODS:")
    for pod in evidence["pods"]:

        print("Name:", pod["name"])
        print("Phase:", pod["phase"])
        print("Ready:", pod["ready"])

        for container in pod["containers"]:

            print("Container:", container["name"])
            print("Restarts:", container["restart_count"])
            print("Current state:", container["state"])
            print("Previous state:", container["last_state"])

            if container.get("previous_logs"):
                print("Previous logs:")
                print(container["previous_logs"])

            if container.get("log_error"):
                print("Previous log retrieval:", container["log_error"])

    print("\nDEPLOYMENTS:")
    print(json.dumps(evidence["deployments"], indent=2))

    print("\nKUBERNETES EVENTS:")
    print(json.dumps(evidence["events"], indent=2))

    print("\nFULL EVIDENCE:")
    print(json.dumps(evidence, indent=2))

    print("\nKUBERNETES INVESTIGATION COMPLETED.")


if __name__ == "__main__":
    main()
