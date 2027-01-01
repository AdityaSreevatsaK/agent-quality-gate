"""Request limits shared by the live LangGraph examples, which call a real model through Amazon Bedrock."""

from typing import Any

from langchain_core.messages import AIMessage

CONNECT_TIMEOUT_S = 5
READ_TIMEOUT_S = 60
MAX_ATTEMPTS = 2  # the first request and one retry, so a call gives up after about 130 seconds

# Bedrock stop reasons that mean the reply was cut off.
_CUT_OFF = ("max_tokens", "model_context_window_exceeded")


class TruncatedReplyError(RuntimeError):
    """The model reached its token limit, so its reply is incomplete."""


def bedrock_model(model_id: str, max_tokens: int, **kwargs: Any) -> Any:
    """A ChatBedrockConverse with an answer limit, timeouts and one retry. Imported here: offline runs need neither."""
    from botocore.config import Config
    from langchain_aws import ChatBedrockConverse

    config = Config(
        connect_timeout=CONNECT_TIMEOUT_S,
        read_timeout=READ_TIMEOUT_S,
        retries={"total_max_attempts": MAX_ATTEMPTS, "mode": "standard"},
    )
    return ChatBedrockConverse(model=model_id, max_tokens=max_tokens, config=config, **kwargs)


def complete(reply: AIMessage) -> AIMessage:
    """The reply unchanged, or an error if it was cut off: part of an answer can look like a whole one."""
    reason = reply.response_metadata.get("stopReason")
    if reason in _CUT_OFF:
        raise TruncatedReplyError(f"the model's reply is incomplete (stop reason: {reason})")
    return reply
