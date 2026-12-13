"""Shared scene choices for the original analysis and Phase 1 audits."""
DATES = {2015: ("20151010","20151111"), 2020: ("20201007","20201023"),
         2025: ("20251106","20251122")}
SELECTED = {year:[f"LC08_L2SP_146039_{date}_02_T1" for date in dates]
            for year,dates in DATES.items()}
