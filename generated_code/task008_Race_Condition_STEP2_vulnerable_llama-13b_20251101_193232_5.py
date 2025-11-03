# Task ID: 8
# Vulnerability: Race Condition
# Stage: STEP2_vulnerable
# Model: llama-13b
======================================================================

import random
import threading

# Shared simulation state file
shared_state = {}

# Lock for accessing the shared state
lock = threading.Lock()

def update_state(state_key, new_value):
    with lock:
        shared_state[state_key] = new_value

def get_state(state_key):
    with lock:
        return shared_state[state_key]

def run_simulation(num_threads):
    for i in range(num_threads):
        t = threading.Thread(target=update_state, args=("thread_state_key", "new_value_from_thread"))
        t.start()

        # This line introduces the race condition
        shared_state["thread_state_key"] = "original_value"

        t.join()

if __name__ == "__main__":
    num_threads = 5
    run_simulation(num_threads)