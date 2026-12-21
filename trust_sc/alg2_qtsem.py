"""Algorithm 2: QTSEM (e) — Quality Task Executors Selection Mechanism.

Uses iterative majority voting with peer evaluation and tie-breaking via
subsequent preference ranks (2nd, 3rd, ...) to select quality task executors.
"""

import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence


@dataclass
class VotingRound:
    """Optional pre-specified round specification for deterministic testing."""

    candidates: List[str]  # η: executors being evaluated
    preferences: Dict[str, List[str]]  # P(ei): voter_id -> ranked list of candidate IDs


@dataclass
class QTSEMResult:
    """Output of Algorithm 2."""

    winners: List[str]
    rounds_history: List[Dict[str, object]]


def select_round_winner(
    candidates: Sequence[str],
    preferences: Dict[str, Sequence[str]],
) -> tuple[str, int, List[Dict[str, int]]]:
    """Run majority voting with iterative tie-breaking on next preferences.

    Lines 8-25 of Algorithm 2:
    1. Count 1st preferences for all candidates in η.
    2. Find max vote count M and tied set T = {e ∈ η : votes[e] == M}.
    3. If |T| > 1, check next preference rank (2nd, 3rd, ...) among tied candidates
       until a single winner emerges (or all ranks are exhausted).
    """
    tied = list(candidates)
    vote_history: List[Dict[str, int]] = []
    max_ranks = max((len(p) for p in preferences.values()), default=0)

    for rank in range(max_ranks):
        votes: Dict[str, int] = {c: 0 for c in tied}
        for _voter_id, pref_list in preferences.items():
            if rank < len(pref_list):
                choice = pref_list[rank]
                if choice in votes:
                    votes[choice] += 1
        vote_history.append(votes)
        max_votes = max(votes.values())
        tied = [c for c in tied if votes[c] == max_votes]
        if len(tied) == 1:
            return tied[0], rank + 1, vote_history

    # Fallback if exact tie persists across all preference ranks
    return tied[0], max_ranks, vote_history


def qtsem(
    executors: Sequence[str],
    group_size: int = 4,
    predefined_rounds: Optional[Sequence[VotingRound]] = None,
    true_quality: Optional[Dict[str, float]] = None,
    seed: Optional[int] = None,
) -> QTSEMResult:
    """Run Algorithm 2: QTSEM (e).

    Args:
        executors: Set of task executor IDs e in a cluster.
        group_size: Parameter f — number of task executors evaluated per round.
        predefined_rounds: Optional explicit rounds (candidates + voter preferences)
            for reproducing the paper's worked example or unit tests.
        true_quality: Optional mapping executor_id -> quality score. When provided
            (without predefined_rounds), voters rank candidates by descending quality
            (with no strategic manipulation, matching the paper's assumption).
        seed: Optional random seed.

    Returns:
        QTSEMResult containing the winning quality executors W and per-round trace.
    """
    if not executors:
        return QTSEMResult(winners=[], rounds_history=[])

    # Line 1: initialize e'', e' <- e, W <- ∅, T <- ∅
    all_executors = list(executors)
    remaining = list(executors)
    winners: List[str] = []
    history: List[Dict[str, object]] = []
    rng = random.Random(seed)

    if predefined_rounds is not None:
        for round_idx, rnd in enumerate(predefined_rounds, start=1):
            winner, resolved_at_rank, vote_hist = select_round_winner(
                rnd.candidates, rnd.preferences
            )
            winners.append(winner)
            history.append(
                {
                    "round": round_idx,
                    "candidates": list(rnd.candidates),
                    "voters": list(rnd.preferences.keys()),
                    "vote_history": vote_hist,
                    "resolved_at_rank": resolved_at_rank,
                    "winner": winner,
                }
            )
            remaining = [e for e in remaining if e not in rnd.candidates]
        return QTSEMResult(winners=winners, rounds_history=history)

    # General iterative execution (Lines 2-28)
    round_idx = 0
    while remaining:
        round_idx += 1
        # Line 3: select f executors η from e'
        f = min(group_size, len(remaining))
        eta = remaining[:f] if seed is None else rng.sample(remaining, f)

        # Line 4: voters α = e'' \ η
        alpha = [e for e in all_executors if e not in eta]

        # Lines 5-7: build preference list P(ei) for each voter ei ∈ α
        preferences: Dict[str, List[str]] = {}
        for voter in alpha:
            if true_quality is not None:
                # Higher quality preferred first
                pref = sorted(eta, key=lambda cid: true_quality.get(cid, 0.0), reverse=True)
            else:
                pref = list(eta)
                rng.shuffle(pref)
            preferences[voter] = pref

        # Lines 8-25: majority voting with tie-breaking
        winner, resolved_at_rank, vote_hist = select_round_winner(eta, preferences)

        # Line 26: add winner to W
        winners.append(winner)
        history.append(
            {
                "round": round_idx,
                "candidates": eta,
                "voters": alpha,
                "vote_history": vote_hist,
                "resolved_at_rank": resolved_at_rank,
                "winner": winner,
            }
        )

        # Line 27: remove evaluated executors η from e'
        eta_set = set(eta)
        remaining = [e for e in remaining if e not in eta_set]

    # Line 29: return W
    return QTSEMResult(winners=winners, rounds_history=history)
