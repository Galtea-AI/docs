"""
Shared test helpers for documentation code examples.

Centralizes the private `_Galtea__client` workaround for API calls that the
SDK does not yet expose publicly. When the SDK adds these methods, update
only this file. Also holds the polling waits the snippets share, so a
generation failure reports the same way everywhere.
"""

import os
import time

import requests
from galtea import Dataset, DatasetStatus, Galtea

# A generation job in one of these states will never write a file URI.
_TERMINAL_DATASET_FAILURES = frozenset({DatasetStatus.FAILED.value, DatasetStatus.CANCELLED.value})


# The API answers a decision metric create with a 400 holding one of these texts when decision metrics
# cannot be used on the deployment: the flag is off, or no decision model is selectable.
_DECISION_METRICS_OFF_TEXTS = (
    "not enabled on this deployment",
    "No decision model is selectable",
)


def _get_client(galtea: Galtea):
    """Return the internal HTTP client, raising if unavailable."""
    client = getattr(galtea, "_Galtea__client", None)
    if client is None:
        raise ValueError("Could not access Galtea client for direct API call")
    return client


def create_test_product(
    galtea: Galtea,
    name: str,
    description: str = "Test product created for documentation examples",
    *,
    capabilities: str = "answer questions",
    inabilities: str = "none",
    policies: str = "",
) -> str:
    """Create a test product via direct API call and return its ID.

    The SDK does not expose ``products.create()``, so this helper uses the
    internal HTTP client.  All doc-example scripts should call this function
    instead of accessing ``_Galtea__client`` directly.
    """
    client = _get_client(galtea)
    response = client.post(
        "products",
        json={
            "name": name,
            "description": description,
            "capabilities": capabilities,
            "inabilities": inabilities,
            "policies": policies,
        },
    )
    return response.json()["id"]


def wait_for_dataset_ready(
    galtea: Galtea,
    dataset_id: str,
    *,
    label: str = "dataset",
    timeout_seconds: int = 120,
    poll_seconds: int = 1,
) -> Dataset:
    """Poll a dataset until its generation job publishes the file URI.

    Stops on the first terminal failure status and reports the reason the API
    recorded. Polling only ``uri`` cannot tell a failed job from a slow one, so a
    broken job would otherwise burn the whole timeout and then blame the wait.

    ``timeout_seconds`` is wall clock, not a poll count: request latency eats into
    the budget rather than extending it, so a slow API yields fewer polls over the
    same ceiling.
    """
    deadline = time.monotonic() + timeout_seconds
    dataset = galtea.datasets.get(dataset_id=dataset_id)
    while True:
        if dataset.uri:
            return dataset

        status = str(getattr(dataset.status, "value", dataset.status) or "UNKNOWN").upper()
        if status in _TERMINAL_DATASET_FAILURES:
            raise ValueError(
                f"Generation of {label} {dataset_id} ended as {status}: {dataset.error or 'no reason reported'}"
            )
        if time.monotonic() >= deadline:
            raise ValueError(
                f"Generation of {label} {dataset_id} produced no file URI within {timeout_seconds}s. "
                f"Last status: {status}. Error: {dataset.error or 'none'}"
            )

        print(f"Waiting for {label} file to be ready (status: {status})...")
        time.sleep(poll_seconds)
        dataset = galtea.datasets.get(dataset_id=dataset_id)


def list_users(galtea: Galtea, organization_id: str, limit: int = 1) -> list[dict]:
    """Fetch users by organization via direct API call.

    The SDK does not expose a ``users.list()`` method.
    """
    client = _get_client(galtea)
    response = client.get("users", params={"organizationIds": organization_id, "limit": limit})
    return response.json()


def list_selectable_decision_models(galtea: Galtea) -> list[dict]:
    """List the decision models that the deployment offers, by name, through the client of ``galtea``.

    The listing has no default order, so it sorts by name: a snippet that takes the first model gets the same one on every run.
    The SDK does not expose a models listing. The client holds the API URL, the key and the extra
    headers (``base_url``, ``headers``, ``GALTEA_API_URL``, ``GALTEA_EXTRA_HEADERS``), so a gateway works.
    """
    client = _get_client(galtea)
    response = client.get("evaluatorModels", params={"kind": "DECISION", "selectable": "true", "sort": ["name", "asc"]})
    return response.json()


def raise_unless_decision_metrics_are_off(galtea: Galtea, body: dict) -> None:
    """Explain a ``None`` from ``metrics.create`` of a decision metric: skip when decision metrics are
    unusable on this deployment, fail on any other cause.

    ``metrics.create`` returns ``None`` on any error and drops the API answer, so this sends the same
    ``body`` to ``POST /metrics`` and reads the answer. The mocked stack (``GALTEA_E2E_MOCKED=1``) never
    skips: any refusal there fails. A repeat that succeeds is deleted, then fails
    the caller: the SDK create failed for a reason that the API does not share.
    """
    client = _get_client(galtea)
    try:
        response = client.post("metrics", json=body)
    except requests.exceptions.HTTPError as error:
        status_code, text = error.response.status_code, error.response.text
        if os.environ.get("GALTEA_E2E_MOCKED") == "1":
            # The mocked stack turns decision metrics on, so a skip there would hide a broken flag.
            raise ValueError(f"Decision metrics must work in the mocked stack: {status_code} {text}") from error
        if status_code == 400 and any(off_text in text for off_text in _DECISION_METRICS_OFF_TEXTS):
            print("Decision metrics cannot be used on this deployment; skipped.")
            return
        raise ValueError(f"Creating the decision metric failed: {status_code} {text}") from error
    client.delete(f"metrics/{response.json()['id']}")
    raise ValueError("The SDK could not create the decision metric, but the API accepted the same request")
