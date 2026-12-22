"""Milestone 4: reads the plan of Terraform before anything is built.

    terraform -chdir=infra plan -out=dev.tfplan
    terraform -chdir=infra show -json dev.tfplan > infra/plan.json
    python3 tools/check_plan.py

It writes the part of the plan that the course page needs to evidence/plan.json.
"""

import json
import re
import sys
from pathlib import Path

DONE = "plan ok: private, tagged, and no secret in it"


def as_list(value):
    return value if isinstance(value, list) else [value]


def plan_problems(changes):
    """What must be repaired in the resource_changes of a plan. An empty list is good."""
    made = [(one["type"], one["address"], one["change"].get("after") or {}) for one in changes
            if one.get("mode", "managed") == "managed" and "create" in one["change"]["actions"]]
    kinds = [kind for kind, _, _ in made]
    found = []
    for wanted, why in {
        "aws_lambda_function": "the product runs as a function",
        "aws_cloudwatch_log_group": "without it, the logs are kept for ever",
        "aws_secretsmanager_secret": "the place for the model key",
        "aws_budgets_budget": "it tells you when something costs money",
    }.items():
        if wanted not in kinds:
            found.append(f"the plan creates no {wanted}: {why}. Plan from an empty emulator")
    for kind, name, after in made:
        text = json.dumps(after)
        if kind == "aws_lambda_function_url" and after.get("authorization_type") != "AWS_IAM":
            found.append(f"{name}: everybody could call this address and spend your money. Leave it out, or use authorization_type = \"AWS_IAM\"")
        if kind == "aws_lambda_permission" and after.get("principal") == "*":
            found.append(f"{name}: principal \"*\" lets everybody call the function")
        if kind.startswith(("aws_security_group", "aws_vpc_security_group_ingress")) and "egress" not in kind and after.get("type") != "egress":
            rules = after.get("ingress") if kind == "aws_security_group" else after
            if re.search(r'"(0\.0\.0\.0/0|::/0)"', json.dumps(rules)):
                found.append(f"{name}: this port is open to the whole internet")
        if kind == "aws_s3_bucket" and "aws_s3_bucket_public_access_block" not in kinds:
            found.append(f"{name}: a bucket needs an aws_s3_bucket_public_access_block")
        if kind == "aws_db_instance" and after.get("publicly_accessible"):
            found.append(f"{name}: the database is public")
        if after.get("secret_string") or after.get("password"):
            found.append(f"{name}: the plan holds the value of a secret. Use the argument that ends in _wo, with an ephemeral variable")
        if re.search(r"sk-[A-Za-z0-9_-]{20,}|AIza[A-Za-z0-9_-]{30,}|\bA(KIA|SIA)[A-Z0-9]{16}\b", text):
            found.append(f"{name}: this looks like a key. Revoke it, and give it in through a variable")
        if kind == "aws_lambda_function":
            for block in after.get("environment") or []:
                for key, value in (block.get("variables") or {}).items():
                    if re.search(r"(KEY|TOKEN|PASSWORD|SECRET)$", key) and value:
                        found.append(f"{name}: the setting {key} stands in the plan. Give the function the name of the secret, not its value")
            if not 0 < (after.get("timeout") or 3) <= 120:
                found.append(f"{name}: a timeout above 120 seconds lets one bad request cost a lot")
        if kind == "aws_cloudwatch_log_group" and not after.get("retention_in_days"):
            found.append(f"{name}: say how long the logs are kept, with retention_in_days")
        if kind in ("aws_iam_role_policy", "aws_iam_policy") and after.get("policy"):
            for rule in as_list(json.loads(after["policy"])["Statement"]):
                actions, places = as_list(rule.get("Action", [])), as_list(rule.get("Resource", []))
                if rule.get("Effect") == "Allow" and (any(one == "*" or one.endswith(":*") for one in actions) or "*" in places):
                    found.append(f"{name}: a rule allows everything of a service, or on every resource. Name the actions and the resources")
        if kind == "aws_iam_role_policy_attachment" and re.search(r"FullAccess|AdministratorAccess|PowerUser", str(after.get("policy_arn"))):
            found.append(f"{name}: this ready-made policy allows far too much")
        if "tags_all" in after and not (after["tags_all"] or {}).get("project"):
            found.append(f"{name}: it has no tag project, so your search for leftovers would miss it. Use default_tags")
    return found


def main():
    path = Path("infra/plan.json")
    if not path.is_file():
        sys.exit("infra/plan.json is missing. The three commands are at the top of this file.")
    changes = json.loads(path.read_text(encoding="utf-8")).get("resource_changes") or []
    faults = plan_problems(changes)
    Path("evidence").mkdir(exist_ok=True)
    kept = [{key: one[key] for key in ("address", "mode", "type") if key in one}
            | {"change": {"actions": one["change"]["actions"], "after": one["change"].get("after")}} for one in changes]
    if not any("value of a secret" in fault or "looks like a key" in fault or "stands in the plan" in fault for fault in faults):
        Path("evidence/plan.json").write_text(json.dumps({"resource_changes": kept}, indent=1) + "\n", encoding="utf-8")
    for one in changes:
        print("/".join(one["change"]["actions"]), one["address"])
    print("\n".join(["Repair this:", *faults]) if faults else DONE)
    return bool(faults)


if __name__ == "__main__":
    sys.exit(main())
