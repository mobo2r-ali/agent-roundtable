
"""Markdown minutes rendering and file export."""
from pathlib import Path

from core.models import AgentStatus, RoundtableResult
from core.summary import Summary
from core.voting import VotingResult, VoteChoice


def render_minutes(
    result: RoundtableResult,
    summary: Summary,
    voting: VotingResult,
) -> str:
    lines = [
        f"# صورت‌جلسه میزگرد: {result.topic}",
        "",
        f"تعداد دورها: {len(result.rounds)}",
        "",
        "## ۱. جمع‌بندی",
        "",
        "### توافق‌ها",
        "",
    ]

    lines.extend(_markdown_list(summary.agreements))

    lines.extend(["", "### اختلاف‌نظرها", ""])
    lines.extend(_markdown_list(summary.disagreements))

    lines.extend(["", "### ریسک‌ها", ""])
    lines.extend(_markdown_list(summary.risks))

    lines.extend([
        "",
        "### پیشنهاد نهایی",
        "",
        summary.recommendation,
        "",
        "## ۲. نتیجه رأی‌گیری",
        "",
        f"- موافق: {voting.yes_count}",
        f"- مخالف: {voting.no_count}",
        f"- ممتنع: {voting.abstain_count}",
        f"- وضعیت پیشنهاد: {'تأیید شد' if voting.approved else 'تأیید نشد'}",
        "",
        "| ایجنت | رأی | توضیح | خطا |",
        "|---|---|---|---|",
    ])

    for vote in voting.votes:
        reason = _escape_table(vote.reason)
        error = _escape_table(vote.error or "-")
        lines.append(
            f"| {_escape_table(vote.agent_name)} "
            f"| {vote.choice.value} | {reason} | {error} |"
        )

    lines.extend(["", "## ۳. متن گفت‌وگو", ""])

    for round_record in result.rounds:
        lines.extend([
            f"### دور {round_record.round_number}",
            "",
        ])

        for reply in round_record.replies:
            lines.extend([
                f"**{reply.agent_name}** — {reply.status.value}",
                "",
            ])

            if reply.status is AgentStatus.SUCCEEDED:
                lines.extend([reply.content, ""])
            elif reply.error:
                lines.extend([f"خطا: {reply.error}", ""])

    if result.stopped_reason:
        lines.extend([
            "## علت توقف میزگرد",
            "",
            result.stopped_reason,
            "",
        ])

    if summary.used_fallback:
        lines.extend([
            "> توجه: جمع‌بندی با روش جایگزین تولید شده است.",
            "",
        ])

    return "\n".join(lines).rstrip() + "\n"


def save_minutes(
    markdown: str,
    output_path: str | Path = "minutes.md",
) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(markdown, encoding="utf-8")
    return path


def _markdown_list(items: list[str]) -> list[str]:
    if not items:
        return ["- موردی ثبت نشده است."]
    return [f"- {item}" for item in items]


def _escape_table(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")
