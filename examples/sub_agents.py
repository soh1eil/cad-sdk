"""Two workers build one project at the same time, each in its own session and part.

    export CAD_MCP_URL=...        # your private link from the Agents page
    python examples/sub_agents.py [--delete]
"""
from __future__ import annotations

import argparse
import os
import threading

from cadclient import CadError, Client, ops

BASE = [
    {"id": "base_sk", "type": "sketch", "plane": "XY", "entities": [{"kind": "rect", "w": "width", "h": "width"}]},
    {"id": "base_body", "type": "extrude", "sketch": "base_sk", "distance": "base_t", "operation": "new"},
]
PEG = [
    {"id": "peg_sk", "type": "sketch", "plane": {"base": "XY", "offset": "base_t"},
     "entities": [{"kind": "circle", "at": [0, 0], "d": "peg_d"}]},
    {"id": "peg_body", "type": "extrude", "sketch": "peg_sk", "distance": 12, "operation": "new"},
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--delete", action="store_true", help="delete the project afterwards")
    args = parser.parse_args()
    client = Client.from_mcp_url(os.environ["CAD_MCP_URL"])
    project = client.create_project("two workers")
    print("watch it:", project.url)
    try:
        # The lead fixes what the parts share before anyone starts.
        client.apply_changes(project.id, [ops.set_parameters(width=40, base_t=5, peg_d=10)])
        base = client.start_work(project.id, worker="base", part="base plate")
        peg = client.start_work(project.id, worker="peg", part="peg")

        failures: list[BaseException] = []

        def work(session, features):
            try:
                state = session.add_features(*features)
                if not state.ok:
                    raise RuntimeError(state.errors)
            except BaseException as error:  # shown by the lead below
                failures.append(error)

        threads = [threading.Thread(target=work, args=a) for a in ((base, BASE), (peg, PEG))]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        if failures:
            raise failures[0]

        try:  # a worker may not change another worker's part
            peg.apply_changes([ops.update_feature("base_body", distance=7)])
        except CadError as error:
            print("refused:", error.code)

        base.finish("base plate done")
        peg.finish("peg done")

        # The lead checks the whole.
        state = client.wait_for_build(project.id)
        print(f"build ok={state.ok}, {state.build.props['solids']} bodies, "
              f"{state.build.props['bbox']['size']} mm")
    finally:
        if args.delete:
            client.delete_project(project.id)


if __name__ == "__main__":
    main()
