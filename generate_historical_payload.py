#!/usr/bin/env python3
"""Thin root entrypoint wrapper delegating to clover_api.analytics.historical_builder."""
import runpy

if __name__ == "__main__":
    runpy.run_module("clover_api.analytics.historical_builder", run_name="__main__")
