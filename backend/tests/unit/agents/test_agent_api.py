from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.api.v1.endpoints.agents import ResumeRequest, public_snapshot


def test_resume_requires_run_id():
    with pytest.raises(ValidationError):
        ResumeRequest.model_validate({"decision": "approve"})


def test_resume_rejects_invalid_decision():
    with pytest.raises(ValidationError):
        ResumeRequest.model_validate({"decision": "execute", "run_id": str(uuid4())})


def test_resume_accepts_bound_run():
    run_id = uuid4()
    assert ResumeRequest(decision="reject", run_id=run_id).run_id == run_id


@pytest.mark.parametrize("source", ["input", "update"])
def test_transitional_checkpoint_is_not_public(source):
    assert (
        public_snapshot(
            SimpleNamespace(values={"run_id": "old"}, metadata={"source": source})
        )
        is None
    )


def test_empty_checkpoint():
    assert public_snapshot(SimpleNamespace(values={}, metadata={})) is None
