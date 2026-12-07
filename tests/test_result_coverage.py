from carl.contracts import PostRequest, ResultCoverage
from carl.validators import validate


def test_history_flags_recommendations_even_when_requested_count_matches():
    result = validate(PostRequest(
        request_id="history", user_query="Show two applications", original_response="History and recommendations",
        result_coverage=ResultCoverage(intent="application_history", requested_count=2,
                                       displayed_item_types=["application", "recommendation", "application"]),
    ))
    assert [item.check_id for item in result.issues] == ["output.application_history"]
    assert result.checks_performed == ["output.result_count", "output.application_history"]


def test_absent_display_metadata_is_distinct_from_an_empty_list():
    request = PostRequest(
        request_id="recommendations", user_query="Show two jobs", original_response="Jobs",
        result_coverage=ResultCoverage(intent="recommendations", requested_count=2),
    )
    assert validate(request).status == "NEEDS_EVIDENCE"
    request.result_coverage.displayed_item_types = []
    assert [item.check_id for item in validate(request).issues] == ["output.result_count"]
