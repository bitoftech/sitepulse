"""Tests for the CAA check (dnspython is mocked)."""

from unittest.mock import MagicMock, patch

import dns.resolver

from sitepulse.checks.base import Severity
from sitepulse.checks.caa import CAACheck
from sitepulse.checks.registry import CHECKS


def _rdata(text):
    record = MagicMock()
    record.to_text.return_value = text
    return record


def _run(records=None, error=None, url="https://example.com"):
    with patch("sitepulse.checks.caa.dns.resolver.Resolver") as mock_cls:
        resolver = mock_cls.return_value
        if error is not None:
            resolver.resolve.side_effect = error
        else:
            resolver.resolve.return_value = [_rdata(r) for r in (records or [])]
        return CAACheck().run(url)


def test_caa_records_pass():
    result = _run(records=['0 issue "letsencrypt.org"'])
    assert result.worst == Severity.PASS
    assert "letsencrypt.org" in result.findings[0].message


def test_no_answer_warns():
    result = _run(error=dns.resolver.NoAnswer())
    assert result.worst == Severity.WARNING
    assert "No CAA records" in result.findings[0].message


def test_nxdomain_warns():
    assert _run(error=dns.resolver.NXDOMAIN()).worst == Severity.WARNING


def test_resolver_failure_does_not_raise():
    result = _run(error=Exception("SERVFAIL"))
    assert result.worst == Severity.WARNING
    assert "Could not read CAA" in result.findings[0].message


def test_unparseable_url_is_critical():
    assert CAACheck().run("not a url").worst == Severity.CRITICAL


def test_registered():
    assert CHECKS["caa"] is CAACheck
