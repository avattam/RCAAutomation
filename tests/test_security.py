"""Unit tests for SQL Safety Validator and PII Masker."""

import pytest
from rca.security.sql_safety import SQLSafetyValidator, QueryValidationError
from rca.security.pii_masker import PIIMasker


def test_sql_safety_valid_select():
    valid_query = "SELECT user_id, email FROM users WHERE status = 'active';"
    assert SQLSafetyValidator.validate(valid_query) is True


def test_sql_safety_valid_with_cte():
    valid_cte = "WITH active_u AS (SELECT * FROM users) SELECT COUNT(*) FROM active_u;"
    assert SQLSafetyValidator.validate(valid_cte) is True


def test_sql_safety_blocks_drop_table():
    dangerous_query = "DROP TABLE users;"
    with pytest.raises(QueryValidationError):
        SQLSafetyValidator.validate(dangerous_query)


def test_sql_safety_blocks_delete():
    dangerous_query = "DELETE FROM users WHERE user_id = 101;"
    with pytest.raises(QueryValidationError):
        SQLSafetyValidator.validate(dangerous_query)


def test_pii_masker_emails_and_ips():
    masker = PIIMasker()
    original_text = "User alice@corp.com with IP 192.168.1.5 reported issue on 2026-08-10."
    masked, mapping = masker.mask(original_text)

    assert "alice@corp.com" not in masked
    assert "192.168.1.5" not in masked
    assert "<MASKED_EMAIL_1>" in masked
    assert "<MASKED_IP_2>" in masked

    unmasked = masker.unmask(masked, mapping)
    assert unmasked == original_text
