
from core.voting import Vote, VoteChoice, VotingResult


def make_result(choices):
    return VotingResult(
        votes=[
            Vote(
                agent_name=f"agent_{index}",
                choice=choice,
            )
            for index, choice in enumerate(choices)
        ]
    )


def test_two_yes_one_abstain_is_approved():
    result = make_result([
        VoteChoice.YES,
        VoteChoice.YES,
        VoteChoice.ABSTAIN,
    ])

    assert result.approved is True


def test_one_yes_two_abstain_is_not_approved():
    result = make_result([
        VoteChoice.YES,
        VoteChoice.ABSTAIN,
        VoteChoice.ABSTAIN,
    ])

    assert result.approved is False


def test_one_yes_one_no_one_abstain_is_not_approved():
    result = make_result([
        VoteChoice.YES,
        VoteChoice.NO,
        VoteChoice.ABSTAIN,
    ])

    assert result.approved is False


def test_no_votes_is_not_approved():
    assert VotingResult(votes=[]).approved is False
