import os
from pathlib import Path

from kubernetes import client
from kubernetes.client.exceptions import ApiException


def create_kubernetes_clients():

    api_url = os.environ["K8S_API_URL"]
    token_path = Path(os.environ["K8S_TOKEN_FILE"])
    ca_path = Path(os.environ["K8S_CA_FILE"])

    if not token_path.is_file() or not ca_path.is_file():
        raise RuntimeError("Kubernetes credentials are missing")

    # Read the token on every investigation.
    # This allows token renewal without rebuilding the image.
    token = token_path.read_text(encoding="utf-8").strip()

    if not token:
        raise RuntimeError("Kubernetes token is empty")

    configuration = client.Configuration()
    configuration.host = api_url
    configuration.verify_ssl = True
    configuration.ssl_ca_cert = str(ca_path)

    configuration.api_key["BearerToken"] = token
    configuration.api_key_prefix["BearerToken"] = "Bearer"

    api_client = client.ApiClient(configuration)

    return (
        api_client,
        client.CoreV1Api(api_client),
        client.AppsV1Api(api_client),
    )


def serialize_condition(condition):
    return {
        "type": condition.type,
        "status": condition.status,
        "reason": condition.reason,
        "message": condition.message,
    }


def serialize_container_state(state):

    if not state:
        return None

    if state.waiting:
        return {
            "type": "waiting",
            "reason": state.waiting.reason,
            "message": state.waiting.message,
        }

    if state.terminated:
        terminated = state.terminated

        return {
            "type": "terminated",
            "reason": terminated.reason,
            "exit_code": terminated.exit_code,
            "message": terminated.message,
            "started_at": (
                terminated.started_at.isoformat()
                if terminated.started_at else None
            ),
            "finished_at": (
                terminated.finished_at.isoformat()
                if terminated.finished_at else None
            ),
        }

    if state.running:
        return {
            "type": "running",
            "started_at": (
                state.running.started_at.isoformat()
                if state.running.started_at else None
            ),
        }

    return {"type": "unknown"}


def collect_kubernetes_evidence():

    namespace = os.getenv(
        "K8S_NAMESPACE",
        "opspilot-lab",
    )

    # Keep the initial investigation restricted to our demo workload.
    selector = os.getenv(
        "K8S_LABEL_SELECTOR",
        "app=opspilot-crash-demo",
    )

    api_client, core, apps = create_kubernetes_clients()

    try:
        print("[K8S] Collecting pods...")

        pod_response = core.list_namespaced_pod(
            namespace=namespace,
            label_selector=selector,
            limit=25,
        )

        pods = []
        object_names = set()

        for pod in pod_response.items:

            object_names.add(pod.metadata.name)

            container_results = []

            for container_status in (
                pod.status.container_statuses or []
            ):

                name = container_status.name

                container_data = {
                    "name": name,
                    "ready": container_status.ready,
                    "restart_count": container_status.restart_count,
                    "state": serialize_container_state(
                        container_status.state
                    ),
                    "last_state": serialize_container_state(
                        container_status.last_state
                    ),
                }

                # Retrieve previous terminated-container logs.
                try:
                    previous_logs = core.read_namespaced_pod_log(
                        name=pod.metadata.name,
                        namespace=namespace,
                        container=name,
                        previous=True,
                        tail_lines=50,
                        timestamps=True,
                    )

                    container_data["previous_logs"] = (
                        previous_logs[-2000:]
                    )

                except ApiException as exc:
                    container_data["previous_logs"] = None
                    container_data["log_error"] = (
                        f"Kubernetes API {exc.status}: "
                        "Previous logs unavailable"
                    )

                container_results.append(container_data)

            pods.append({
                "name": pod.metadata.name,
                "namespace": namespace,
                "phase": pod.status.phase,
                "node": pod.spec.node_name,
                "pod_ip": pod.status.pod_ip,
                "ready": all(
                    item["ready"] for item in container_results
                ) if container_results else False,
                "conditions": [
                    serialize_condition(condition)
                    for condition in (pod.status.conditions or [])
                ],
                "containers": container_results,
            })

        print("[K8S] Collecting deployments...")

        deployment_response = apps.list_namespaced_deployment(
            namespace=namespace,
            label_selector=selector,
            limit=25,
        )

        deployments = []

        for deployment in deployment_response.items:

            object_names.add(deployment.metadata.name)

            status = deployment.status

            deployments.append({
                "name": deployment.metadata.name,
                "namespace": namespace,
                "desired_replicas": (
                    deployment.spec.replicas or 0
                ),
                "updated_replicas": (
                    status.updated_replicas or 0
                ),
                "ready_replicas": (
                    status.ready_replicas or 0
                ),
                "available_replicas": (
                    status.available_replicas or 0
                ),
                "unavailable_replicas": (
                    status.unavailable_replicas or 0
                ),
                "conditions": [
                    serialize_condition(condition)
                    for condition in (status.conditions or [])
                ],
            })

        print("[K8S] Collecting events...")

        event_response = core.list_namespaced_event(
            namespace=namespace,
            limit=100,
        )

        events = []

        for event in event_response.items:

            involved = event.involved_object

            if involved.name not in object_names:
                continue

            timestamp = (
                event.event_time
                or event.last_timestamp
                or event.first_timestamp
            )

            events.append({
                "type": event.type,
                "reason": event.reason,
                "message": (event.message or "")[:1200],
                "object_kind": involved.kind,
                "object_name": involved.name,
                "count": event.count,
                "timestamp": (
                    timestamp.isoformat()
                    if timestamp else None
                ),
            })

        events.sort(
            key=lambda item: item["timestamp"] or "",
            reverse=True,
        )

        return {
            "namespace": namespace,
            "label_selector": selector,
            "collection_status": "success",
            "pods": pods,
            "deployments": deployments,
            "events": events[:30],
        }

    finally:
        api_client.close()
