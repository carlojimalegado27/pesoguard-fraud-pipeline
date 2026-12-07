"""Group accounts into rings: connected components of shared devices / IPs.

Two accounts are linked when they used the same handset or signed up from the
same IP. IPs shared by many accounts (mobile carrier gateways / CGNAT) are
ignored because they connect thousands of strangers.
"""

import networkx as nx
import pandas as pd


def model(dbt, session):
    dbt.config(materialized="table")
    max_ip = int(dbt.config.get("shared_ip_max_accounts") or 15)

    links = dbt.ref("int_shared_entities").df()
    links = links[links["accounts_sharing"] >= 2]
    links = links[~((links["entity_type"] == "SIGNUP_IP") & (links["accounts_sharing"] > max_ip))]

    graph = nx.Graph()
    for row in links.itertuples(index=False):
        entity = f"{row.entity_type}:{row.entity_id}"
        graph.add_edge(f"U:{row.user_id}", entity)

    emulators = set(links.loc[links["is_emulator"], "entity_id"])
    rows = []
    components = sorted(nx.connected_components(graph), key=len, reverse=True)
    for i, nodes in enumerate(components, start=1):
        users = sorted(n[2:] for n in nodes if n.startswith("U:"))
        if len(users) < 2:
            continue
        devices = [n.split(":", 1)[1] for n in nodes if n.startswith("DEVICE:")]
        ips = [n.split(":", 1)[1] for n in nodes if n.startswith("SIGNUP_IP:")]
        for user_id in users:
            rows.append({
                "user_id": user_id,
                "ring_id": f"RING-{i:04d}",
                "ring_size": len(users),
                "shared_devices": len(devices),
                "shared_ips": len(ips),
                "uses_emulator": any(d in emulators for d in devices),
            })
    columns = ["user_id", "ring_id", "ring_size", "shared_devices", "shared_ips", "uses_emulator"]
    return pd.DataFrame(rows, columns=columns)
