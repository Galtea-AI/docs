"""
SDK API: Session Update - Additional Examples
Demonstrates use cases for the update method.
"""

from datetime import datetime

from galtea import Galtea

from _test_helpers import create_test_product

run_identifier = datetime.now().strftime("%Y%m%d%H%M%S")

galtea = Galtea(api_key="YOUR_API_KEY")

# Register a product for this demo
product_id = create_test_product(galtea, name="Session Update Demo " + run_identifier)

version = galtea.versions.create(
    product_id=product_id,
    description="Demo version for session update examples",
)
if version is None:
    raise ValueError("version is None")
version_id = version.id

session = galtea.sessions.create(version_id=version_id, is_production=True)
if session is None:
    raise ValueError("session is None")


# @start error_update
try:
    # Your agent logic that might fail
    raise Exception("Connection timeout")
except Exception as e:
    # Record the error in the session
    galtea.sessions.update(
        session_id=session.id,
        error=str(e),
    )
# @end error_update


# @start metadata_update
galtea.sessions.update(
    session_id=session.id,
    metadata={
        "user_tier": "premium",
        "source": "mobile_app",
        "language": "en",
    },
)
# @end metadata_update


# @start metadata_merge
# An update replaces the whole metadata object. To change one key and keep the
# others, read the stored metadata, change the key, and send the merged object.
stored = galtea.sessions.get(session_id=session.id).metadata or {}
galtea.sessions.update(
    session_id=session.id,
    metadata={**stored, "user_tier": "enterprise"},
)
# @end metadata_merge

assert galtea.sessions.get(session_id=session.id).metadata == {
    "user_tier": "enterprise",
    "source": "mobile_app",
    "language": "en",
}

galtea.sessions.update(session_id=session.id, metadata={"user_tier": "free"})
assert galtea.sessions.get(session_id=session.id).metadata == {"user_tier": "free"}, (
    "An update with one key no longer replaces the whole object: update the merge section and its page"
)

# update.mdx and session.mdx say a metadata update works on a closed session and does not reopen it.
galtea.sessions.finish(session_id=session.id)
galtea.sessions.update(session_id=session.id, metadata={"user_tier": "pro"})
closed = galtea.sessions.get(session_id=session.id)
assert closed.metadata == {"user_tier": "pro"}
assert closed.status == "COMPLETED", f"A metadata update changed a closed session to {closed.status}"


# The finish examples use their own fresh session: finishing is terminal, so each example
# closes a session that has not already been errored or finished by the examples above.
session = galtea.sessions.create(version_id=version_id, is_production=True)
if session is None:
    raise ValueError("session is None")

# @start session_finish
# Call finish when the conversation is over. This closes the session (status COMPLETED)
# and makes it eligible for monitor evaluation on the next scan.
galtea.sessions.finish(session_id=session.id, stopping_reason="GOAL_ACHIEVED")
# @end session_finish


session = galtea.sessions.create(version_id=version_id, is_production=True)
if session is None:
    raise ValueError("session is None")

# @start session_finish_default
# Omit stopping_reason to send the default reason ("FINISHED"). The API requires a
# non-empty reason, so the SDK substitutes this token for you.
galtea.sessions.finish(session_id=session.id)
# @end session_finish_default


# === Cleanup ===
galtea.products.delete(product_id=product_id)
