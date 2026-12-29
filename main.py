
"""CLI entry point for the browser-based Agent Roundtable."""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from agents.gemini_browser import (
    GeminiBrowserConfig,
    GeminiBrowserProvider,
    GeminiBrowserSession,
)
from core.finalization import finalize_roundtable
from core.models import Agent, AgentStatus
from core.registry import AgentRegistry
from core.roundtable import Roundtable


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Agent Roundtable — browser-first multi-agent discussions"
    )
    parser.add_argument("topic", help="موضوع میزگرد")
    parser.add_argument(
        "--rounds",
        type=int,
        default=2,
        help="تعداد دورهای بحث (پیش‌فرض: 2)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=120.0,
        help="مهلت پاسخ هر ایجنت بر حسب ثانیه (پیش‌فرض: 120)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("minutes.md"),
        help="مسیر ذخیره صورت‌جلسه (پیش‌فرض: minutes.md)",
    )
    return parser


def build_agents(
    session: GeminiBrowserSession,
    timeout_seconds: float,
) -> tuple[AgentRegistry, Agent]:
    """Create three discussion agents and one independent summarizer."""
    registry = AgentRegistry()

    agent_specs = [
        ("ایده‌پرداز", "ایده‌پرداز؛ ارائه‌دهنده راه‌حل‌ها و فرصت‌های خلاقانه"),
        ("منتقد", "منتقد؛ بررسی‌کننده ضعف‌ها، فرضیات و نقاط شکست"),
        ("حقیقت‌سنج", "حقیقت‌سنج؛ ارزیابی شواهد، صحت ادعاها و عدم‌قطعیت‌ها"),
    ]

    for name, role in agent_specs:
        registry.add(
            Agent(
                name=name,
                role=role,
                provider=GeminiBrowserProvider(session=session),
                timeout_seconds=timeout_seconds,
            )
        )

    summarizer = Agent(
        name="جمع‌بندی‌کننده",
        role=(
            "جمع‌بندی بی‌طرفانه بحث و استخراج توافق‌ها، اختلاف‌ها، ریسک‌ها "
            "و پیشنهاد نهایی"
        ),
        provider=GeminiBrowserProvider(session=session),
        timeout_seconds=timeout_seconds,
    )

    return registry, summarizer


async def run_roundtable(args: argparse.Namespace) -> int:
    if args.rounds < 1:
        print("خطا: تعداد دورها باید حداقل ۱ باشد.")
        return 2

    if args.timeout <= 0:
        print("خطا: مهلت پاسخ باید بیشتر از صفر باشد.")
        return 2

    session = GeminiBrowserSession(
        config=GeminiBrowserConfig(
            response_timeout_seconds=args.timeout,
        )
    )

    registry, summarizer = build_agents(session, args.timeout)
    agents = registry.all()
    providers = [
        agent.provider for agent in agents
    ] + [summarizer.provider]

    try:
        print("\n=== Agent Roundtable ===")
        print(f"موضوع: {args.topic}")
        print(f"تعداد ایجنت‌های بحث: {len(agents)}")
        print(f"تعداد دورها: {args.rounds}")
        print("\nمرورگر Chromium در حالت قابل مشاهده باز خواهد شد.")

        # Open all independent tabs and complete manual login before
        # starting parallel discussion tasks.
        print("\nدر حال آماده‌سازی تب‌های Gemini...")
        for provider in providers:
            await provider.ensure_logged_in()

        print("\nورود و آماده‌سازی تب‌ها انجام شد.")
        print("میزگرد در حال اجراست...\n")

        roundtable = Roundtable(
            agents=agents,
            max_rounds=args.rounds,
        )
        result = await roundtable.run(args.topic)

        for round_record in result.rounds:
            print(f"\n--- دور {round_record.round_number} ---")
            for reply in round_record.replies:
                if reply.status is AgentStatus.SUCCEEDED:
                    print(f"\n[{reply.agent_name}]")
                    print(reply.content)
                else:
                    print(
                        f"\n[{reply.agent_name}] "
                        f"وضعیت: {reply.status.value} | خطا: {reply.error}"
                    )

        if result.stopped_reason:
            print(f"\nتوقف میزگرد: {result.stopped_reason}")

        print("\nدر حال تولید جمع‌بندی، رأی‌گیری و صورت‌جلسه...")

        report = await finalize_roundtable(
            result=result,
            agents=agents,
            summarizer=summarizer,
            output_path=args.output,
            summary_timeout=args.timeout,
            voting_timeout=args.timeout,
        )

        print("\n=== نتیجه نهایی ===")
        print("\nتوافق‌ها:")
        if report.summary.agreements:
            for item in report.summary.agreements:
                print(f"- {item}")
        else:
            print("- موردی ثبت نشد.")

        print("\nاختلاف‌نظرها:")
        if report.summary.disagreements:
            for item in report.summary.disagreements:
                print(f"- {item}")
        else:
            print("- موردی ثبت نشد.")

        print("\nریسک‌ها:")
        if report.summary.risks:
            for item in report.summary.risks:
                print(f"- {item}")
        else:
            print("- موردی ثبت نشد.")

        print("\nپیشنهاد نهایی:")
        print(report.summary.recommendation)

        if report.summary.used_fallback:
            print("\nهشدار: جمع‌بندی با روش جایگزین تولید شد.")

        print("\n=== رأی‌گیری ===")
        for vote in report.voting.votes:
            print(
                f"- {vote.agent_name}: {vote.choice.value}"
                + (f" — {vote.reason}" if vote.reason else "")
                + (f" (خطا: {vote.error})" if vote.error else "")
            )

        print(
            "\nنتیجه رأی‌گیری: "
            + (
                "پیشنهاد تأیید شد."
                if report.voting.approved
                else "پیشنهاد تأیید نشد."
            )
        )
        print(
            f"آرا: موافق {report.voting.yes_count} | "
            f"مخالف {report.voting.no_count} | "
            f"ممتنع {report.voting.abstain_count}"
        )

        print(f"\nصورت‌جلسه ذخیره شد: {report.output_path}")
        return 0

    except KeyboardInterrupt:
        print("\nاجرای میزگرد توسط کاربر متوقف شد.")
        return 130

    except Exception as exc:
        print(f"\nخطای اجرای میزگرد: {type(exc).__name__}: {exc}")
        return 1

    finally:
        # Close each tab first, then close the shared browser session once.
        for provider in providers:
            try:
                await provider.close()
            except Exception as exc:
                print(f"هشدار هنگام بستن تب Gemini: {exc}")

        try:
            await session.close()
        except Exception as exc:
            print(f"هشدار هنگام بستن مرورگر: {exc}")


def main() -> None:
    args = build_parser().parse_args()
    exit_code = asyncio.run(run_roundtable(args))
    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
