"""Generate input.json for Erwin_to_Collibra_V9_OracleExport.py by looking up UUIDs by name.

Reads COLLIBRA_BASE_URL / CLIENT_ID / CLIENT_SECRET from .env, queries the Collibra
REST API (read-only GETs) and writes input.json. Edit the NAMES below to match the
names used in your instance; anything that can't be resolved is written as "" and
reported, so you can fix the name and re-run.

Usage:
    python build_input_json.py [--force] [--out input.json]
    python build_input_json.py --find relation "contains"     # search names to fill in NAMES
"""
import argparse
import json
import os
import sys

import requests
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Names to look up. These are best-effort defaults: verify them for your instance.
# ---------------------------------------------------------------------------

ASSET_TYPES = {  # input.json "Asset Types" -> asset type name
    "entity_asset_type_id": "Data Entity",
    "data_attribute_asset_type_id": "Data Attribute",
    "column_asset_type_id": "Column",
    "table_asset_type_id": "Table",
    "dq_rule_type_id": "Data Quality Rule",
    "sa_asset_type_id": "System",
    "model_asset_type_id": "Data Model",
}

# Note: the script reads description_type_id from the "Asset Types" section but uses it
# as an *attribute* type, so it is resolved from attribute types and written there.
ATTRIBUTE_TYPES = {  # input.json "Attribute types" -> attribute type name
    "logical_data_type_atr_id": "Logical Data Type",
    "physical_data_type_attr_id": "Technical Data Type",
    "null_attr_type_id": "Nullable",
    "primary_key_type_id": "Primary Key",
    "is_fk_attr_type_id": "Is Foreign Key",
    "physical_only_type_id": "Physical Only",
    "logical_only_type_id": "Logical Only",
    "domain_attr_type_id": "Domain",
}
DESCRIPTION_ATTRIBUTE = "Description"
ID_ATTRIBUTE = None  # e.g. "erwin ID": name of an attribute type for the erwin id (script never sets it today)

# input.json "Relations types" -> (source asset type, role, target asset type)
# `role` is the text read from the source side, e.g. "contains" for Data Entity -> Data Attribute.
RELATION_TYPES = {
    "data_entity_contains_data_attribute_rel_id": ("Data Entity", "contains", "Data Attribute"),
    "column_to_table_rel_id": ("Column", "is part of", "Table"),
    "data_attribute_to_column_relation": ("Data Attribute", "is implemented by", "Column"),
    "data_attr_targets_data_attr": ("Data Attribute", "targets", "Data Attribute"),
    "data_asset_groups_data_asset_rel": ("Data Asset", "groups", "Data Asset"),
    "asset_governed_by_gov_asset_rel_type_id": ("Asset", "is governed by", "Governance Asset"),
    "member_represented_by_sa_rel_type_id": ("Person", "is represented by", "System"),
}

# input.json "Domains" -> domain name, or "Community/Domain" if a name is not unique
DOMAINS = {
    "logicalDomainId": "Erwin Logical",
    "physicaldomainId": "Erwin Physical",
    "model_domain_id": "Erwin Models",
}

# ---------------------------------------------------------------------------


def get_token(base):
    resp = requests.post(
        f"{base}/rest/oauth/v2/token",
        auth=(os.environ["CLIENT_ID"], os.environ["CLIENT_SECRET"]),
        data={"grant_type": "client_credentials"},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def fetch_all(base, headers, path):
    """Page through a Collibra list endpoint and return every result."""
    results, offset, limit = [], 0, 1000
    while True:
        resp = requests.get(
            f"{base}{path}", headers=headers, params={"offset": offset, "limit": limit}, timeout=60
        )
        resp.raise_for_status()
        page = resp.json().get("results", [])
        results.extend(page)
        if len(page) < limit:
            return results
        offset += limit


def norm(s):
    return " ".join((s or "").lower().split())


def pick(candidates, label):
    """Return (id, error) for a list of {id, ...} candidates."""
    if len(candidates) == 1:
        return candidates[0]["id"], None
    if not candidates:
        return "", f"{label}: not found"
    return "", f"{label}: {len(candidates)} matches, be more specific"


def by_name(items, name, label):
    return pick([i for i in items if norm(i["name"]) == norm(name)], f"{label} '{name}'")


def domain_lookup(domains, spec):
    if "/" in spec:
        community, name = (p.strip() for p in spec.split("/", 1))
        cands = [
            d for d in domains
            if norm(d["name"]) == norm(name) and norm(d.get("parent", {}).get("name", "")) == norm(community)
        ]
        # fall back: communities are returned under "parent" or "community" depending on version
        if not cands:
            cands = [
                d for d in domains
                if norm(d["name"]) == norm(name) and norm(d.get("community", {}).get("name", "")) == norm(community)
            ]
        return pick(cands, f"domain '{spec}'")
    return by_name(domains, spec, "domain")


def relation_lookup(rels, source, role, target, label):
    cands = [
        r for r in rels
        if norm(r.get("role")) == norm(role)
        and norm(r.get("sourceType", {}).get("name")) == norm(source)
        and norm(r.get("targetType", {}).get("name")) == norm(target)
    ]
    return pick(cands, f"relation '{source} {role} {target}'")


def find(base, headers, kind, text):
    paths = {"asset": "/rest/2.0/assetTypes", "attribute": "/rest/2.0/attributeTypes",
             "relation": "/rest/2.0/relationTypes", "domain": "/rest/2.0/domains"}
    for item in fetch_all(base, headers, paths[kind]):
        if kind == "relation":
            line = f"{item.get('sourceType', {}).get('name')} | {item.get('role')} | {item.get('targetType', {}).get('name')}"
        else:
            line = item["name"]
        if norm(text) in norm(line):
            print(f"{item['id']}  {line}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="input.json")
    ap.add_argument("--force", action="store_true", help="overwrite the output file if it exists")
    ap.add_argument("--find", nargs=2, metavar=("KIND", "TEXT"),
                    help="list names containing TEXT; KIND is asset|attribute|relation|domain")
    args = ap.parse_args()

    load_dotenv()
    base = os.environ["COLLIBRA_BASE_URL"].rstrip("/")
    headers = {"Authorization": f"Bearer {get_token(base)}"}

    if args.find:
        find(base, headers, *args.find)
        return

    if os.path.exists(args.out) and not args.force:
        sys.exit(f"{args.out} already exists; use --force to overwrite")

    asset_types = fetch_all(base, headers, "/rest/2.0/assetTypes")
    attr_types = fetch_all(base, headers, "/rest/2.0/attributeTypes")
    rel_types = fetch_all(base, headers, "/rest/2.0/relationTypes")
    domains = fetch_all(base, headers, "/rest/2.0/domains")

    errors = []

    def resolve(result):
        value, err = result
        if err:
            errors.append(err)
        return value

    out = {
        "Collibra": {"url": base, "userid": "", "password": ""},
        "Erwin files": {"entities_file": "", "sa_file": "", "models_file": ""},
        "Asset Types": {k: resolve(by_name(asset_types, v, "asset type")) for k, v in ASSET_TYPES.items()},
        "Attribute types": {k: resolve(by_name(attr_types, v, "attribute type")) for k, v in ATTRIBUTE_TYPES.items()},
        "Relations types": {
            k: resolve(relation_lookup(rel_types, *spec, label=k)) for k, spec in RELATION_TYPES.items()
        },
        "Domains": {k: resolve(domain_lookup(domains, v)) for k, v in DOMAINS.items()},
    }
    out["Asset Types"]["description_type_id"] = resolve(by_name(attr_types, DESCRIPTION_ATTRIBUTE, "attribute type"))
    if ID_ATTRIBUTE:
        out["Attribute types"]["id_attr_type_id"] = resolve(by_name(attr_types, ID_ATTRIBUTE, "attribute type"))

    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
        f.write("\n")

    print(f"Wrote {args.out}")
    if errors:
        print("\nUnresolved (written as \"\"): edit the names at the top of this script, or use --find:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
