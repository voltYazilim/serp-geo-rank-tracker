#!/usr/bin/env python3
"""Backwards-compatible CLI entrypoint for serp-geo-rank-tracker."""

from serp_geo_rank_tracker.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
