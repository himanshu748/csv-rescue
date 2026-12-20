"""Code merged after the deterministic worker for single-file Agentverse hosting."""
from datetime import datetime, timezone
from uuid import uuid4

from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement, ChatMessage, EndSessionContent, StartSessionContent,
    TextContent, chat_protocol_spec,
)

agent = Agent()
chat = Protocol(spec=chat_protocol_spec)
MAX_CHAT_BYTES = 4000

def answer(text):
    if len(text) > MAX_CHAT_BYTES or len(text.encode("utf-8")) > MAX_CHAT_BYTES:
        return "That input exceeds the chat limit. Split synthetic examples into batches under 4 KB."
    key = " ".join(text.casefold().split())
    action = "repair" if re.search(r"\b(repair|clean|fix)\b", key) else "audit" if "audit" in key else None
    match = re.fullmatch(r"\s*(audit|repair) synthetic csv\s*\n```csv\s*\n(.*?)\n```\s*", text,
                         flags=re.IGNORECASE | re.DOTALL)
    sample = bool(re.search(r"\b(sample|example|demo|fixture)\b", key))
    if match:
        action, csv_text = match.groups()
        source = csv_text.encode("utf-8")
    elif action and sample and "\n" not in text.strip() and "```" not in text:
        source = SAMPLE
    else:
        return ("CSV Rescue checks workshop and event exports. Ask **audit sample** for a row-by-row check, "
                "then **repair sample** for clean CSV and the review queue. For your own synthetic example, "
                "send **audit synthetic csv** or **repair synthetic csv**, then one fenced `csv` block "
                "(4 KB max). Do not send real personal information, passwords or confidential data.")
    try:
        report = rescue(source)
    except CsvError as err:
        return f"I couldn't read that CSV: {err} The original was not modified."
    c = report["counts"]
    lead = (f"**CSV Rescue · {action.lower()} complete**\n\n"
            f"**{c['input']}** input rows · **{c['ready']}** ready · **{c['review']}** for review · "
            f"**{c['duplicates']}** exact duplicates removed.\n\n")
    if action.lower() == "audit":
        visible = report["issues"][:18]
        detail = "\n".join(f"- Line {i['row']}: **{i['kind']}**. {i['detail']}" for i in visible)
        if c["issues"] > len(visible):
            detail += f"\n- {c['issues'] - len(visible)} more issue(s) not shown in chat."
        if not detail:
            detail = "No issues found."
        followup = "Ask **repair sample** to get both CSVs." if sample and not match else (
            "Resend the same block with **repair synthetic csv** to get both CSVs.")
        return lead + detail + "\n\n" + followup
    export = report["cleanCsv"].rstrip("\r\n")
    review = report["reviewCsv"].rstrip("\r\n")
    # Markdown fences are longer than any backtick run in the data.
    fence = "`" * max(3, 1 + max((len(m.group()) for m in re.finditer(r"`+", export + "\n" + review)), default=0))
    output = lead + "**Ready to import**\n" + fence + "csv\n" + export + "\n" + fence
    if c["review"]:
        output += "\n\n**Needs human review (not discarded)**\n" + fence + "csv\n" + review + "\n" + fence
    if len(output.encode("utf-8")) > 8500:
        return lead + "The two output tables are too large for chat. Split the input into smaller batches and rerun."
    return output + "\n\nReview the exports before importing. The source was not modified."


@chat.on_message(ChatMessage)
async def handle_message(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(sender, ChatAcknowledgement(timestamp=datetime.now(timezone.utc), acknowledged_msg_id=msg.msg_id))
    text = "\n".join(item.text for item in msg.content if isinstance(item, TextContent))
    if text.strip() or (not any(isinstance(item, EndSessionContent) for item in msg.content) and
                        any(isinstance(item, StartSessionContent) for item in msg.content)):
        await ctx.send(sender, ChatMessage(timestamp=datetime.now(timezone.utc), msg_id=uuid4(),
            content=[TextContent(type="text", text=answer(text))]))


@chat.on_message(ChatAcknowledgement)
async def handle_acknowledgement(ctx: Context, sender: str, msg: ChatAcknowledgement):
    pass


agent.include(chat, publish_manifest=True)
