
import json

from core.summary import SummaryGenerator


def test_parse_standard_json():
    response = json.dumps(
        {
            "agreements": ["مورد اول"],
            "disagreements": ["مورد دوم"],
            "risks": ["ریسک اول"],
            "recommendation": "پیشنهاد نهایی",
        },
        ensure_ascii=False,
    )

    summary = SummaryGenerator()._parse_response(response)

    assert summary.used_fallback is False
    assert summary.agreements == ["مورد اول"]
    assert summary.disagreements == ["مورد دوم"]
    assert summary.risks == ["ریسک اول"]
    assert summary.recommendation == "پیشنهاد نهایی"


def test_parse_gemini_json_tree():
    response = '''
JSON
Tree
Code
{
Copy path
agreements
:
[
Copy path
0
:
"توافق اول"
Copy path
1
:
"توافق دوم"
]
Copy path
disagreements
:
[
Copy path
0
:
"اختلاف اول"
]
Copy path
risks
:
[
Copy path
0
:
"ریسک اول"
]
Copy path
recommendation
:
"پیشنهاد نهایی"
}
'''

    summary = SummaryGenerator()._parse_response(response)

    assert summary.used_fallback is False
    assert summary.agreements == ["توافق اول", "توافق دوم"]
    assert summary.disagreements == ["اختلاف اول"]
    assert summary.risks == ["ریسک اول"]
    assert summary.recommendation == "پیشنهاد نهایی"


def test_invalid_tree_raises_error():
    response = '''
JSON
Tree
Code
{
agreements
:
[
}
'''

    try:
        SummaryGenerator()._parse_response(response)
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid JSON Tree should raise ValueError")
