"""ANLS CAPILLARY TRAFFIC MANAGER — how many bots may occupy a capillary at once.

Enforces per-capillary occupancy against a capacity derived from the arteriole cross-section
(floor(0.10 * pi * r^2 / a_bot), i.e. a 10% volume fraction). Entry requests that exceed capacity
are refused and counted as jams.

This is the ONLY bot-to-bot interaction in the production engine. It is statistical, not
hydrodynamic: there is no pairwise coupling term anywhere in run_swarm_fast. That is a deliberate
compute simplification, and it is defensible for the collective mean-field term (the swarm vortex
is ~nm/s at any achievable density), but it does NOT capture near-field pairwise effects, which
reach ~90 um/s between bots in contact inside a capillary queue.
"""

import numpy as np

class SwarmTrafficManager:
    """Manages bot positions and enforces capacity-per-capillary.
    
    In reality, capillaries are 6-15μm wide and 200-500μm long. 
    A 3μm bot fills part of the lumen. Multiple bots can occupy
    different positions along the capillary length.
    """
    STATE_WALL = 0
    STATE_CAP_ENTRY = 1
    STATE_TISSUE = 2
    STATE_CAP_EXIT = 3
    STATE_DONE = 4

    def __init__(self, n_bots, n_capillaries, cap_capacity=1):
        self.n_bots = n_bots
        self.n_caps = n_capillaries
        if isinstance(cap_capacity, (list, np.ndarray)):
            self.cap_capacity = np.array(cap_capacity, dtype=np.int32)
        else:
            self.cap_capacity = np.full(n_capillaries, cap_capacity, dtype=np.int32)
        self.bot_state = np.zeros(n_bots, dtype=np.int32)
        self.bot_cap_id = np.full(n_bots, -1, dtype=np.int32)
        self.cap_occupants = np.zeros(n_capillaries, dtype=np.int32)  # count, not single ID
        self.cap_queue = [[] for _ in range(n_capillaries)]
        self.total_entries = 0
        self.total_exits = 0
        self.total_jams = 0

    def request_entry(self, bot_id, cap_id):
        if cap_id < 0 or cap_id >= self.n_caps:
            return False
        if self.cap_occupants[cap_id] >= self.cap_capacity[cap_id]:
            if bot_id not in self.cap_queue[cap_id]:
                self.cap_queue[cap_id].append(bot_id)
            self.total_jams += 1
            return False
        self.cap_occupants[cap_id] += 1
        self.bot_state[bot_id] = self.STATE_CAP_ENTRY
        self.bot_cap_id[bot_id] = cap_id
        self.total_entries += 1
        return True

    def exit_capillary(self, bot_id):
        cap_id = self.bot_cap_id[bot_id]
        if cap_id < 0:
            return
        self.cap_occupants[cap_id] = max(0, self.cap_occupants[cap_id] - 1)
        self.bot_state[bot_id] = self.STATE_WALL
        self.bot_cap_id[bot_id] = -1
        self.total_exits += 1
        # Clear queue for this cap — swarm loop handles retry via request_entry
        # self.cap_queue[cap_id].clear()  <-- REMOVED BUG

    def stats(self):
        return {
            'n_on_wall': int((self.bot_state == self.STATE_WALL).sum()),
            'n_in_cap': int((self.bot_state == self.STATE_CAP_ENTRY).sum() +
                           (self.bot_state == self.STATE_TISSUE).sum()),
            'n_exiting': int((self.bot_state == self.STATE_CAP_EXIT).sum()),
            'n_done': int((self.bot_state == self.STATE_DONE).sum()),
            'total_entries': self.total_entries,
            'total_exits': self.total_exits,
            'total_jams': self.total_jams,
            'queue_lengths': [len(q) for q in self.cap_queue],
        }


# ============================================================
# INTEGRATED AI AGENT: CNN + BC Policy + Heuristic Fallback
# ============================================================
