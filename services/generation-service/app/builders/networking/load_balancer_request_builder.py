"""
Builder for LOAD_BALANCER_REQUEST log entries.
"""

import random
from datetime import datetime
from typing import Any, Dict

from app.builders.networking.base_networking_builder import BaseNetworkingBuilder


class LoadBalancerRequestBuilder(BaseNetworkingBuilder):
    """
    Builds LOAD_BALANCER_REQUEST log entries (httpRequest + jsonPayload).

    Mirrors the real GCP HTTP(S) Load Balancer access log schema:
    - httpRequest (method, url, status, size, latency, userAgent)
    - backend service routing
    - cache status
    - client geo-location
    """

    GEO_LOCATIONS = [
        {"country": "US", "region": "California",   "city": "Mountain View"},
        {"country": "US", "region": "New York",     "city": "New York"},
        {"country": "GB", "region": "England",      "city": "London"},
        {"country": "DE", "region": "Bavaria",      "city": "Munich"},
        {"country": "JP", "region": "Tokyo",        "city": "Tokyo"},
        {"country": "IN", "region": "Maharashtra",  "city": "Mumbai"},
        {"country": "SG", "region": "Singapore",    "city": "Singapore"},
        {"country": "AU", "region": "New South Wales", "city": "Sydney"},
    ]

    def build(
        self,
        timestamp: datetime,
        should_fail: bool = False,
        **kwargs: Any
    ) -> Dict[str, Any]:

        insert_id = self._insert_id()
        trace_id = self._trace_id()
        span_id = self._span_id()

        lb_type = self.networking_gen.generate_lb_type()
        forwarding_rule = self.networking_gen.generate_forwarding_rule_name()
        backend_service = self.networking_gen.generate_backend_service_name()

        method = self.networking_gen.generate_http_method()
        path = self.networking_gen.generate_http_path()
        status = (
            self.networking_gen.generate_http_status(error_rate=0.20)
            if should_fail
            else self.networking_gen.generate_http_status(error_rate=0.05)
        )
        latency_ms = self.networking_gen.generate_latency_ms()
        req_size = self.networking_gen.generate_request_size_bytes()
        resp_size = self.networking_gen.generate_response_size_bytes()
        user_agent = self.networking_gen.generate_user_agent()
        client_ip = self.networking_gen.generate_external_ip()
        backend_ip = self.networking_gen.generate_internal_ip()
        cache_hit = random.random() < 0.15

        geo = random.choice(self.GEO_LOCATIONS)

        # Severity based on status code
        if status >= 500:
            severity = "ERROR"
        elif status >= 400:
            severity = "WARNING"
        else:
            severity = "INFO"

        scheme = "https" if lb_type == "HTTPS" else "http"
        url = f"{scheme}://api.example.com{path}"

        json_payload = {
            "statusDetails": (
                "response_sent_by_backend"
                if status < 400
                else "backend_error"
            ),
            "forwardingRule": {
                "configId": str(random.randint(10**12, 10**13 - 1))
            },
            "backendTargetProjectNumber": f"projects/{self.project_id}",
            "backendGroups": [
                f"projects/{self.project_id}/zones/us-central1-a"
                f"/instanceGroups/{backend_service}-ig"
            ],
            "cacheId": f"{geo['country']}-{geo['city'].replace(' ', '').upper()}",
            "cacheDecision": [
                "RESPONSE_HAS_CONTENT_TYPE",
                "REQUEST_HAS_AUTHORIZATION" if not cache_hit else "CACHE_MODE_USE_ORIGIN_HEADERS"
            ],
            "backendServiceName": backend_service,
            "remoteIp": client_ip,
            "clientIp": client_ip,
            "clientGeoLocation": geo
        }

        http_request = {
            "requestMethod":  method,
            "requestUrl":     url,
            "requestSize":    str(req_size),
            "status":         status,
            "responseSize":   str(resp_size),
            "userAgent":      user_agent,
            "remoteIp":       client_ip,
            "serverIp":       backend_ip,
            "latency":        f"{latency_ms / 1000:.3f}s",
            "cacheLookup":    True,
            "cacheHit":       cache_hit,
            "cacheValidatedWithOriginServer": not cache_hit,
            "cacheFillBytes": str(resp_size) if not cache_hit else "0"
        }

        return {
            "insertId":         insert_id,
            "logName":          (
                f"projects/{self.project_id}/logs"
                f"/requests"
            ),
            "severity":         severity,
            "timestamp":        self._fmt(timestamp),
            "receiveTimestamp": self._fmt(self._receive_ts(timestamp)),
            "resource": {
                "type": "http_load_balancer",
                "labels": {
                    "project_id":            self.project_id,
                    "forwarding_rule_name":  forwarding_rule,
                    "url_map_name":          f"{backend_service}-url-map",
                    "target_proxy_name":     f"{backend_service}-target-proxy",
                    "backend_service_name":  backend_service,
                    "zone":                  "global",
                    "region":                ""
                }
            },
            "httpRequest": http_request,
            "jsonPayload":  json_payload,
            "labels": {
                "forwarding_rule":  forwarding_rule,
                "backend_service":  backend_service,
                "status_code":      str(status),
                "cache_hit":        str(cache_hit).lower()
            },
            "trace":  f"projects/{self.project_id}/traces/{trace_id}",
            "spanId": span_id
        }
