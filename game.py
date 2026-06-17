"""
Game Ops System - Backend Script
Author: Backend Engineer Assignment Submission
Description: Processes multiplayer game match data to generate leaderboard,
             detect suspicious players, and suggest matchmaking groups.
"""

import pandas as pd
import json
from collections import defaultdict
from tabulate import tabulate

# ─────────────────────────────────────────────
# 1. SAMPLE DATA
# ─────────────────────────────────────────────

raw_data = [
    # Normal players
    {"player_id": "P001", "match_id": "M001", "region": "India",  "device": "Android", "ping": 55,  "score": 3200,  "kills": 18, "deaths": 4, "match_duration_seconds": 420},
    {"player_id": "P002", "match_id": "M001", "region": "India",  "device": "Android", "ping": 70,  "score": 2800,  "kills": 14, "deaths": 5, "match_duration_seconds": 430},
    {"player_id": "P003", "match_id": "M002", "region": "SEA",    "device": "iOS",     "ping": 90,  "score": 99000, "kills": 250,"deaths": 0, "match_duration_seconds": 60},   # CHEAT
    {"player_id": "P004", "match_id": "M002", "region": "India",  "device": "PC",      "ping": 40,  "score": 3500,  "kills": 20, "deaths": 6, "match_duration_seconds": 460},
    {"player_id": "P005", "match_id": "M003", "region": "Europe", "device": "Android", "ping": 130, "score": 1200,  "kills": 6,  "deaths": 8, "match_duration_seconds": 390},
    # Extra players for better demo
    {"player_id": "P006", "match_id": "M003", "region": "Europe", "device": "PC",      "ping": 25,  "score": 4100,  "kills": 22, "deaths": 3, "match_duration_seconds": 450},
    {"player_id": "P007", "match_id": "M004", "region": "SEA",    "device": "Console", "ping": 80,  "score": 2500,  "kills": 12, "deaths": 7, "match_duration_seconds": 400},
    {"player_id": "P008", "match_id": "M004", "region": "India",  "device": "Android", "ping": 65,  "score": 3100,  "kills": 17, "deaths": 5, "match_duration_seconds": 415},
    {"player_id": "P009", "match_id": "M005", "region": "India",  "device": "PC",      "ping": 30,  "score": 4800,  "kills": 25, "deaths": 2, "match_duration_seconds": 480},
    {"player_id": "P010", "match_id": "M005", "region": "SEA",    "device": "Android", "ping": 95,  "score": 1800,  "kills": 9,  "deaths": 9, "match_duration_seconds": 360},
    {"player_id": "P011", "match_id": "M006", "region": "Europe", "device": "iOS",     "ping": 110, "score": 88000, "kills": 200,"deaths": 0, "match_duration_seconds": 90},   # CHEAT
    {"player_id": "P012", "match_id": "M006", "region": "India",  "device": "Android", "ping": 60,  "score": 2600,  "kills": 13, "deaths": 6, "match_duration_seconds": 405},
]

df = pd.DataFrame(raw_data)


# ─────────────────────────────────────────────
# 2. SUSPICIOUS PLAYER DETECTION
# ─────────────────────────────────────────────

THRESHOLDS = {
    "max_score_per_minute": 2000,    # Reasonable max score/min
    "max_kills_per_minute": 10,      # Reasonable max kills/min
    "max_kd_ratio": 12,              # K/D ratio beyond this is suspicious
    "min_match_duration_sec": 120,   # A real match should be at least 2 min
    "high_score_short_game": 5000,   # Score > this in a short match = suspicious
    "zero_death_kill_threshold": 15, # ≥15 kills with 0 deaths = suspicious
}

df["kd_ratio"]      = (df["kills"] / df["deaths"].replace(0, 1)).round(2)
duration_min        = (df["match_duration_seconds"] / 60).replace(0, 0.001)
df["score_per_min"] = (df["score"] / duration_min).round(1)
kills_per_min       = df["kills"] / duration_min

def build_reasons(row):
    reasons = []
    if row["score_per_min"] > THRESHOLDS["max_score_per_minute"]:
        reasons.append(f"Score/min={row['score_per_min']} (limit {THRESHOLDS['max_score_per_minute']})")
    if (row["kills"] / max(row["match_duration_seconds"]/60, 0.001)) > THRESHOLDS["max_kills_per_minute"]:
        reasons.append("Kills/min too high")
    if row["deaths"] == 0 and row["kills"] >= THRESHOLDS["zero_death_kill_threshold"]:
        reasons.append(f"0 deaths with {row['kills']} kills")
    if row["match_duration_seconds"] < THRESHOLDS["min_match_duration_sec"] and row["score"] > THRESHOLDS["high_score_short_game"]:
        reasons.append(f"Score={row['score']} in {row['match_duration_seconds']}s")
    if row["kd_ratio"] > THRESHOLDS["max_kd_ratio"]:
        reasons.append(f"K/D={row['kd_ratio']} (limit {THRESHOLDS['max_kd_ratio']})")
    return reasons

df["suspicious_reasons"] = df.apply(build_reasons, axis=1)
df["is_suspicious"]      = df["suspicious_reasons"].apply(lambda x: len(x) > 0)


# ─────────────────────────────────────────────
# 3. LEADERBOARD
# ─────────────────────────────────────────────
# Rules:
#   - Only non-suspicious players are ranked
#   - Higher score → better rank
#   - Tie-break 1: fewer deaths
#   - Tie-break 2: higher kills
#   - Suspicious players shown separately as FLAGGED

clean_df = df[~df["is_suspicious"]].copy()
clean_df = clean_df.sort_values(
    by=["score", "deaths", "kills"],
    ascending=[False, True, False]
).reset_index(drop=True)

clean_df["global_rank"] = clean_df.index + 1

# Region-wise rank
clean_df["region_rank"] = (
    clean_df.groupby("region")["score"]
    .rank(method="first", ascending=False)
    .astype(int)
)


# ─────────────────────────────────────────────
# 4. MATCHMAKING
# ─────────────────────────────────────────────
# Algorithm:
#   Step 1 – Group by region (same region = same server)
#   Step 2 – Within region, split by ping bucket (low/medium/high)
#   Step 3 – Within ping bucket, split by skill tier (score-based)
#   Step 4 – Assign group IDs

all_players = df.copy()

# Optimized matchmaking categorization using vectorized pd.cut instead of .apply() loops
all_players["ping_bucket"] = pd.cut(
    all_players["ping"], 
    bins=[-1, 70, 110, float('inf')], 
    labels=["low", "medium", "high"]
).astype(str)

all_players["skill_tier"] = pd.cut(
    all_players["score"], 
    bins=[-1, 2000, 3500, float('inf')], 
    labels=["bronze", "silver", "gold"]
).astype(str)

matchmaking_groups = {}
group_id = 1

for region, region_group in all_players.groupby("region"):
    for ping_bkt, ping_group in region_group.groupby("ping_bucket"):
        for tier, tier_group in ping_group.groupby("skill_tier"):
            if len(tier_group) == 0:
                continue
            group_key = f"G{group_id:03d}"
            matchmaking_groups[group_key] = {
                "group_id": group_key,
                "region": region,
                "ping_bucket": ping_bkt,
                "skill_tier": tier,
                "players": tier_group["player_id"].tolist(),
                "avg_ping": round(tier_group["ping"].mean(), 1),
                "avg_score": round(tier_group["score"].mean(), 1),
                "player_count": len(tier_group),
            }
            group_id += 1


# ─────────────────────────────────────────────
# 5. PRINT RESULTS
# ─────────────────────────────────────────────

print("=" * 70)
print("  GAME OPS SYSTEM — RESULTS")
print("=" * 70)

# ── Leaderboard ──
print("\n📊 GLOBAL LEADERBOARD (clean players only)\n")
lb_display = clean_df[[
    "global_rank", "player_id", "region", "score", "kills", "deaths", "kd_ratio", "region_rank"
]].copy()
lb_display.columns = ["Rank", "Player", "Region", "Score", "Kills", "Deaths", "K/D", "RegionRank"]
lb_display["K/D"] = lb_display["K/D"].round(2)
print(tabulate(lb_display, headers="keys", tablefmt="fancy_grid", showindex=False))

# ── Region leaderboards ──
print("\n🌏 REGION-WISE LEADERBOARD\n")
for region in clean_df["region"].unique():
    r_df = clean_df[clean_df["region"] == region].sort_values("region_rank")
    print(f"  Region: {region}")
    r_disp = r_df[["region_rank", "player_id", "score", "kills", "deaths"]].copy()
    r_disp.columns = ["#", "Player", "Score", "Kills", "Deaths"]
    print(tabulate(r_disp, headers="keys", tablefmt="simple", showindex=False))
    print()

# ── Suspicious Players ──
print("\n🚨 SUSPICIOUS / FLAGGED PLAYERS\n")
sus_df = df[df["is_suspicious"]][["player_id", "match_id", "score", "kills", "deaths",
                                   "match_duration_seconds", "suspicious_reasons"]].copy()
sus_df.columns = ["Player", "Match", "Score", "Kills", "Deaths", "Duration(s)", "Reasons"]
sus_df["Reasons"] = sus_df["Reasons"].apply(lambda x: "; ".join(x))
print(tabulate(sus_df, headers="keys", tablefmt="fancy_grid", showindex=False))

# ── Matchmaking ──
print("\n🎮 MATCHMAKING GROUPS\n")
for gid, g in matchmaking_groups.items():
    print(f"  {gid} | Region: {g['region']:<8} | Ping: {g['ping_bucket']:<7} | "
          f"Tier: {g['skill_tier']:<7} | Players: {', '.join(g['players'])} | "
          f"AvgPing: {g['avg_ping']}ms | AvgScore: {g['avg_score']}")

print("\n" + "=" * 70)
print("  SUMMARY")
print("=" * 70)
print(f"  Total players processed : {len(df)}")
print(f"  Clean players (ranked)  : {len(clean_df)}")
print(f"  Flagged players         : {df['is_suspicious'].sum()}")
print(f"  Matchmaking groups      : {len(matchmaking_groups)}")
print("=" * 70)

# Export JSON for dashboard
output = {
    "leaderboard": clean_df[["global_rank","player_id","region","score","kills","deaths","kd_ratio","region_rank","device","ping"]].to_dict(orient="records"),
    "suspicious": df[df["is_suspicious"]][["player_id","match_id","score","kills","deaths","match_duration_seconds","suspicious_reasons"]].assign(
        suspicious_reasons=lambda x: x["suspicious_reasons"].apply(lambda r: "; ".join(r))
    ).to_dict(orient="records"),
    "matchmaking": list(matchmaking_groups.values()),
    "stats": {
        "total": len(df),
        "clean": len(clean_df),
        "flagged": int(df["is_suspicious"].sum()),
        "groups": len(matchmaking_groups),
    }
}

with open("game_ops_output.json", "w") as f:
    json.dump(output, f, indent=2)

print("\n✅ JSON output saved to game_ops_output.json")