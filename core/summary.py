
"""Structured roundtable summaries with a safe fallback."""
import asyncio
import json
import re
from dataclasses import dataclass, field

from core.models import Agent, AgentStatus, RoundtableResult


@dataclass(slots=True)
class Summary:
    agreements: list[str] = field(default_factory=list)
    disagreements: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)
    recommendation: str = ""
    used_fallback: bool = False


class SummaryGenerator:
    FIELDS = ("agreements", "disagreements", "risks", "recommendation")

    def __init__(
        self,
        summarizer: Agent | None = None,
        timeout_seconds: float = 120.0,
    ):
        if timeout_seconds <= 0:
            raise ValueError("مهلت جمع‌بندی باید بیشتر از صفر باشد.")

        self.summarizer = summarizer
        self.timeout_seconds = timeout_seconds

    async def generate(self, result: RoundtableResult) -> Summary:
        transcript = self._build_transcript(result)

        if not transcript:
            return self._fallback("هیچ پاسخ موفقی برای جمع‌بندی وجود ندارد.")

        if self.summarizer is None:
            return self._fallback(
                "ایجنت جمع‌بندی‌کننده برای این میزگرد تعیین نشده است."
            )

        prompt = self._build_prompt(result.topic, transcript)

        try:
            response = await asyncio.wait_for(
                self._ask_summarizer(prompt),
                timeout=self.timeout_seconds,
            )
            return self._parse_response(response)

        except asyncio.TimeoutError:
            return self._fallback("زمان مجاز جمع‌بندی به پایان رسید.")

        except Exception as exc:
            return self._fallback(
                f"جمع‌بندی‌کننده ناموفق بود: {type(exc).__name__}: {exc}"
            )

    async def _ask_summarizer(self, prompt: str) -> str:
        await self.summarizer.provider.ensure_logged_in()
        return await self.summarizer.provider.send_message(prompt)

    @staticmethod
    def _build_transcript(result: RoundtableResult) -> str:
        lines = []

        for round_record in result.rounds:
            lines.append(f"دور {round_record.round_number}")

            for reply in round_record.replies:
                if reply.status is AgentStatus.SUCCEEDED:
                    lines.append(f"{reply.agent_name}: {reply.content}")

        return "\n".join(lines)

    @staticmethod
    def _build_prompt(topic: str, transcript: str) -> str:
        return f"""
شما ایجنت جمع‌بندی‌کننده یک میزگرد هستید.

موضوع:
{topic}

متن بحث:
{transcript}

پاسخ را فقط به شکل JSON معتبر و با ساختار زیر ارائه کن.
مقادیر agreements، disagreements و risks باید آرایه‌ای از رشته‌ها باشند.

{{
  "agreements": ["موارد مورد توافق"],
  "disagreements": ["موارد اختلاف"],
  "risks": ["ریسک‌ها و نکات مهم"],
  "recommendation": "پیشنهاد نهایی"
}}

فقط بر اساس متن بحث نتیجه‌گیری کن.
اگر موردی در متن وجود ندارد، آرایه مربوطه را خالی بگذار.
""".strip()

    def _parse_response(self, response: str) -> Summary:
        if not isinstance(response, str) or not response.strip():
            raise ValueError("پاسخ جمع‌بندی خالی است.")

        cleaned = response.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.I)
        cleaned = re.sub(r"\s*```$", "", cleaned)

        # First try ordinary JSON, including JSON surrounded by prose.
        start = cleaned.find("{")
        end = cleaned.rfind("}")

        if start != -1 and end > start:
            try:
                data = json.loads(cleaned[start:end + 1])
                return self._summary_from_dict(data)
            except (json.JSONDecodeError, ValueError):
                pass

        # Gemini sometimes exposes JSON as a visual Tree representation.
        data = self._parse_tree_response(cleaned)
        return self._summary_from_dict(data)

    @classmethod
    def _parse_tree_response(cls, response: str) -> dict:
        lines = [
            line.strip()
            for line in response.splitlines()
            if line.strip()
            and line.strip().casefold() not in {
                "json", "tree", "code", "copy path"
            }
        ]

        data = {}

        for field_name in cls.FIELDS:
            field_index = cls._find_field(lines, field_name)

            if field_index is None:
                raise ValueError(
                    f"فیلد {field_name} در پاسخ JSON Tree پیدا نشد."
                )

            value_index = field_index + 1

            # Support both "field:" and a separate ":" line.
            if lines[field_index].endswith(":"):
                first_value_index = field_index + 1
            else:
                while (
                    value_index < len(lines)
                    and lines[value_index] != ":"
                ):
                    value_index += 1

                if value_index >= len(lines):
                    raise ValueError(
                        f"جداکننده فیلد {field_name} پیدا نشد."
                    )

                first_value_index = value_index + 1

            while (
                first_value_index < len(lines)
                and lines[first_value_index].casefold() == "copy path"
            ):
                first_value_index += 1

            if field_name == "recommendation":
                if first_value_index >= len(lines):
                    raise ValueError("مقدار recommendation خالی است.")

                raw_value = lines[first_value_index]

                try:
                    value = json.loads(raw_value)
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        "مقدار recommendation در JSON Tree معتبر نیست."
                    ) from exc

                data[field_name] = value
                continue

            # Array field.
            while (
                first_value_index < len(lines)
                and lines[first_value_index] != "["
            ):
                first_value_index += 1

            if first_value_index >= len(lines):
                raise ValueError(
                    f"آرایه {field_name} در پاسخ پیدا نشد."
                )

            items = []
            index = first_value_index + 1

            while index < len(lines):
                line = lines[index]

                if line == "]":
                    break

                if line.casefold() == "copy path":
                    index += 1
                    continue

                # Tree output represents array items as:
                # 0
                # :
                # "item text"
                if re.fullmatch(r"\d+", line):
                    index += 1

                    while (
                        index < len(lines)
                        and lines[index] == "copy path"
                    ):
                        index += 1

                    if index >= len(lines) or lines[index] != ":":
                        raise ValueError(
                            f"ساختار یکی از عناصر {field_name} نامعتبر است."
                        )

                    index += 1

                    while (
                        index < len(lines)
                        and lines[index].casefold() == "copy path"
                    ):
                        index += 1

                    if index >= len(lines):
                        raise ValueError(
                            f"مقدار یکی از عناصر {field_name} وجود ندارد."
                        )

                    try:
                        item = json.loads(lines[index])
                    except json.JSONDecodeError as exc:
                        raise ValueError(
                            f"عنصر آرایه {field_name} قابل خواندن نیست."
                        ) from exc

                    if not isinstance(item, str):
                        raise ValueError(
                            f"عنصر آرایه {field_name} باید رشته باشد."
                        )

                    items.append(item)
                    index += 1
                    continue

                index += 1

            data[field_name] = items

        return data

    @staticmethod
    def _find_field(lines: list[str], field_name: str) -> int | None:
        for index, line in enumerate(lines):
            if line in (field_name, f"{field_name}:"):
                return index

        return None

    @classmethod
    def _summary_from_dict(cls, data: dict) -> Summary:
        if not isinstance(data, dict):
            raise ValueError("ساختار JSON جمع‌بندی معتبر نیست.")

        agreements = cls._string_list(data, "agreements")
        disagreements = cls._string_list(data, "disagreements")
        risks = cls._string_list(data, "risks")
        recommendation = data.get("recommendation")

        if not isinstance(recommendation, str) or not recommendation.strip():
            raise ValueError("پیشنهاد نهایی در جمع‌بندی وجود ندارد.")

        return Summary(
            agreements=agreements,
            disagreements=disagreements,
            risks=risks,
            recommendation=recommendation.strip(),
            used_fallback=False,
        )

    @staticmethod
    def _string_list(data: dict, key: str) -> list[str]:
        value = data.get(key, [])

        if not isinstance(value, list):
            raise ValueError(f"فیلد {key} باید آرایه باشد.")

        if not all(isinstance(item, str) for item in value):
            raise ValueError(f"تمام موارد {key} باید متن باشند.")

        return [item.strip() for item in value if item.strip()]

    @staticmethod
    def _fallback(reason: str) -> Summary:
        return Summary(
            agreements=[],
            disagreements=[],
            risks=[reason],
            recommendation=(
                "جمع‌بندی خودکار انجام نشد. پاسخ‌های اصلی ایجنت‌ها "
                "برای بررسی و تصمیم‌گیری در صورت‌جلسه حفظ شده‌اند."
            ),
            used_fallback=True,
        )
