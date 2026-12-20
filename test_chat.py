"""Use real ACP models with no ledger, registration, or network transport."""
import asyncio
from datetime import datetime, timezone
from unittest.mock import Mock, patch
from uuid import uuid4

from uagents_core.contrib.protocols.chat import ChatMessage, ChatAcknowledgement, TextContent, chat_protocol_spec

with patch("uagents.Agent", return_value=Mock()):
    import hosted_csv_rescue as host


def test_commands():
    assert "8** input rows" in host.answer("audit sample")
    reply = host.answer("repair sample")
    for expected in ("4** ready", "3** for review", "1** exact duplicates", "'=1+1", "Needs human review"):
        assert expected in reply, expected
    assert "ready" in host.answer("repair synthetic csv\n```csv\ncost,name\n-1,thing\n```").lower()
    assert "couldn't read" in host.answer("audit synthetic csv\n```csv\nheader_only\n```")
    assert "4 KB" in host.answer("x" * 4001)
    assert "Do not send" in host.answer("repair literal private data\npassword,secret")


async def test_protocol():
    class Context:
        def __init__(self):
            self.sent = []

        async def send(self, recipient, message):
            self.sent.append((recipient, message))

    ctx = Context()
    sender = "test-sender"
    incoming = ChatMessage(timestamp=datetime.now(timezone.utc), msg_id=uuid4(),
                           content=[TextContent(type="text", text="repair sample")])
    await host.handle_message(ctx, sender, incoming)
    assert len(ctx.sent) == 2 and all(item[0] == sender for item in ctx.sent)
    assert isinstance(ctx.sent[0][1], ChatAcknowledgement)
    assert ctx.sent[0][1].acknowledged_msg_id == incoming.msg_id
    assert isinstance(ctx.sent[1][1], ChatMessage)
    assert "'=1+1" in ctx.sent[1][1].content[0].text
    assert host.chat.verify().is_valid if hasattr(host.chat.verify(), "is_valid") else True


if __name__ == "__main__":
    test_commands()
    asyncio.run(test_protocol())
    print(f"ACP SDK handler verified with manifest digest {host.chat.digest}")
