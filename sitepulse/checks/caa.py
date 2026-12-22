"""DNS CAA record check.

CAA records tell certificate authorities which CAs may issue certificates for
a domain. Without them, any CA can issue one.
"""

from __future__ import annotations

from urllib.parse import urlparse

import dns.resolver

from sitepulse.checks.base import Check, Result, Severity


class CAACheck(Check):
    name = "caa"
    description = "Checks the domain has DNS CAA records restricting certificate issuance."

    def run(self, url: str, timeout: float = 10.0) -> Result:
        result = Result(check_name=self.name)
        hostname = urlparse(url).hostname or ""
        if not hostname:
            result.add(Severity.CRITICAL, f"Could not parse a hostname from {url}.")
            return result

        resolver = dns.resolver.Resolver()
        resolver.lifetime = timeout
        try:
            answers = resolver.resolve(hostname, "CAA")
            records = sorted(rdata.to_text() for rdata in answers)
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            records = []
        except Exception as exc:  # DNS can fail in many ways; report, don't crash
            result.add(
                Severity.WARNING,
                f"Could not read CAA records for {hostname}: {exc}.",
                hostname=hostname,
            )
            return result

        if records:
            result.add(
                Severity.PASS,
                f"CAA records found: {'; '.join(records[:4])}.",
                hostname=hostname,
                records=records,
            )
        else:
            result.add(
                Severity.WARNING,
                f"No CAA records found for {hostname} - consider adding them "
                "so only the CAs you choose can issue certificates.",
                hostname=hostname,
            )
        return result
