"""The voice agent: conversation memory + LLM + safe tool execution.

One call to `run_agent` handles one user turn:
    save user message -> load history -> ask LLM -> run requested tools -> repeat -> save reply
"""

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.ai.llm import LLMProvider, ToolCall
from app.core.config import settings
from app.core.exceptions import AppError
from app.modules.assistant.prompts import build_system_prompt
from app.modules.assistant.tools import TOOLS, Tool, ToolContext, tool_schemas
from app.modules.conversations import repository as conversation_repo
from app.modules.conversations import service as conversation_service
from app.modules.conversations.models import Conversation, Message, MessageRole, MessageType
from app.modules.users.models import User

logger = logging.getLogger(__name__)

Emit = Callable[[str, dict[str, Any]], None]

AWAITING = "awaiting_confirmation"
FALLBACK_REPLY = "Sorry, I couldn't finish that. Could you say it again in a different way?"


@dataclass
class ToolEvent:
    tool: str
    ok: bool
    status: str  # "done" | "confirmation_required" | "error"
    detail: str | None = None
    data: dict[str, Any] | None = None


@dataclass
class AgentResult:
    reply: str
    events: list[ToolEvent] = field(default_factory=list)


def run_agent(
    db: Session,
    user: User,
    conversation: Conversation,
    user_text: str,
    llm: LLMProvider,
    *,
    message_type: MessageType = MessageType.TEXT,
    emit: Emit | None = None,
) -> AgentResult:
    emit = emit or (lambda *_: None)

    history = conversation_repo.recent_messages(
        db, conversation.id, roles=(MessageRole.USER, MessageRole.ASSISTANT), limit=settings.AGENT_HISTORY_LIMIT
    )
    user_message = conversation_service.add_message(db, conversation, MessageRole.USER, user_text, message_type)
    db.commit()  # the user's words are saved even if the AI call fails

    messages: list[dict[str, Any]] = [{"role": "system", "content": build_system_prompt(user)}]
    messages += [{"role": m.role.value, "content": m.content} for m in history]
    messages.append({"role": "user", "content": user_text})

    ctx = ToolContext(db=db, user=user, conversation=conversation)
    result = AgentResult(reply=FALLBACK_REPLY)
    schemas = tool_schemas()

    for _ in range(settings.AGENT_MAX_TOOL_ROUNDS):
        emit("thinking", {})
        response = llm.chat(messages, schemas)

        if not response.tool_calls:
            result.reply = (response.content or "").strip() or FALLBACK_REPLY
            break

        messages.append(
            {
                "role": "assistant",
                "content": response.content or "",
                "tool_calls": [
                    {"id": c.id, "type": "function", "function": {"name": c.name, "arguments": c.arguments}}
                    for c in response.tool_calls
                ],
            }
        )
        for call in response.tool_calls:
            emit("tool_call", {"tool": call.name})
            output, event = execute_tool(ctx, call, turn_started_at=user_message.id)
            result.events.append(event)
            emit("tool_result", {"tool": event.tool, "ok": event.ok, "status": event.status})
            messages.append(
                {"role": "tool", "tool_call_id": call.id, "name": call.name, "content": json.dumps(output, default=str)}
            )

    conversation_service.add_message(db, conversation, MessageRole.ASSISTANT, result.reply)
    db.commit()
    return result


def execute_tool(ctx: ToolContext, call: ToolCall, *, turn_started_at: int) -> tuple[dict[str, Any], ToolEvent]:
    """Validate, authorize and run one tool call. Never raises: errors go back to the model as data."""
    tool = TOOLS.get(call.name)
    if tool is None:
        return _error(call.name, f"Unknown tool '{call.name}'")

    try:
        raw_args = json.loads(call.arguments or "{}")
        args = tool.args_model.model_validate(raw_args)
    except (json.JSONDecodeError, ValidationError) as exc:
        return _error(tool.name, f"Invalid arguments: {_short_validation_message(exc)}")

    try:
        if tool.requires_confirmation:
            if tool.precheck:
                tool.precheck(ctx, args)
            pending = _find_pending(ctx, tool, args, before_message_id=turn_started_at)
            if not args.confirmed or pending is None:
                _save_pending(ctx, tool, args)
                output = {
                    "ok": False,
                    "status": "confirmation_required",
                    "message": "Not executed yet. Read the details back and ask the technician to confirm. "
                    "Call again with confirmed=true only after they say yes in their next message.",
                }
                return output, ToolEvent(tool.name, ok=False, status="confirmation_required")
            _mark_done(ctx, pending)

        output = tool.handler(ctx, args)
    except AppError as exc:  # not found, permission denied, ...
        ctx.db.rollback()
        return _error(tool.name, exc.detail)

    _save_record(ctx, MessageType.TOOL_RESULT, {"tool": tool.name, "result": output})
    ctx.db.commit()
    return output, ToolEvent(tool.name, ok=True, status="done", data=output)


# --------------------------------------------------------------------------- confirmation bookkeeping
# A consequential action runs only if the SAME action was proposed in an EARLIER turn and the
# model now sends confirmed=true. The model can't skip the question by setting confirmed=true at once.


def _find_pending(ctx: ToolContext, tool: Tool, args: Any, *, before_message_id: int) -> Message | None:
    key = tool.confirmation_key(args) if tool.confirmation_key else tool.name
    for message in conversation_repo.recent_tool_calls(ctx.db, ctx.conversation.id):
        record = json.loads(message.content)
        if (
            message.id < before_message_id
            and record.get("state") == AWAITING
            and record.get("tool") == tool.name
            and record.get("key") == key
        ):
            return message
    return None


def _save_pending(ctx: ToolContext, tool: Tool, args: Any) -> None:
    key = tool.confirmation_key(args) if tool.confirmation_key else tool.name
    payload = {"tool": tool.name, "key": key, "state": AWAITING, "args": args.model_dump(mode="json", exclude={"confirmed"})}
    _save_record(ctx, MessageType.TOOL_CALL, payload)
    ctx.db.commit()


def _mark_done(ctx: ToolContext, pending: Message) -> None:
    record = json.loads(pending.content)
    record["state"] = "confirmed"
    pending.content = json.dumps(record)


def _save_record(ctx: ToolContext, message_type: MessageType, payload: dict[str, Any]) -> None:
    conversation_repo.add_message(
        ctx.db,
        Message(
            conversation_id=ctx.conversation.id,
            role=MessageRole.TOOL,
            content=json.dumps(payload, default=str),
            message_type=message_type,
        ),
    )


def _error(tool_name: str, detail: str) -> tuple[dict[str, Any], ToolEvent]:
    logger.info("Tool %s rejected: %s", tool_name, detail)
    return {"ok": False, "status": "error", "error": detail}, ToolEvent(tool_name, ok=False, status="error", detail=detail)


def _short_validation_message(exc: Exception) -> str:
    if isinstance(exc, ValidationError):
        return "; ".join(f"{'.'.join(map(str, e['loc'])) or 'arguments'}: {e['msg']}" for e in exc.errors()[:3])
    return "arguments are not valid JSON"
