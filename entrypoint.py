#!/usr/bin/env python3
import os, re, sys, json


def audit_dockerfile(content: str):
    score = 100
    issues = []
    lines = content.splitlines()
    has_user = False
    for idx, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        upper = line.upper()
        if upper.startswith("FROM "):
            img = line.split()[1]
            if img.endswith(":latest") or (":" not in img and "@" not in img and img.lower() != "scratch"):
                score -= 20
                issues.append({"line": idx, "msg": "Pin base image version instead of implicit/explicit :latest"})
        elif upper.startswith("USER "):
            usr = line.split()[1].lower()
            if usr not in ("root", "0"):
                has_user = True
        elif upper.startswith("ADD ") and "http" not in line and ".tar" not in line:
            score -= 10
            issues.append({"line": idx, "msg": "Prefer COPY over ADD for standard local files"})
        elif "apt-get install" in line and "rm -rf /var/lib/apt/lists" not in content:
            score -= 15
            issues.append({"line": idx, "msg": "Clean /var/lib/apt/lists/* in same RUN layer to shrink image"})
        elif re.search(r"(?i)^ENV\s+.*(PASSWORD|SECRET|TOKEN|API_KEY)", line):
            score -= 25
            issues.append({"line": idx, "msg": "Never bake secrets into Dockerfile ENV layers"})
    if not has_user:
        score -= 20
        issues.append({"line": 1, "msg": "Missing non-root USER instruction"})
    return {"score": max(0, score), "issues": issues}


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("INPUT_DOCKERFILE", "Dockerfile")
    min_score = int(os.environ.get("INPUT_MIN_SCORE", "75"))
    if not os.path.exists(path):
        print(f"::warning::Dockerfile not found at {path}; skipping.")
        return 0
    report = audit_dockerfile(open(path, encoding="utf-8").read())
    for it in report["issues"]:
        print(f"::warning file={path},line={it['line']}::{it['msg']}")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            out.write(f"score={report['score']}\n")
    if "GITHUB_STEP_SUMMARY" in os.environ:
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as sm:
            sm.write(f"### 🐳 Dockerfile Audit Score: `{report['score']}/100` (Min `{min_score}`)\n")
    print(json.dumps(report, indent=2))
    return 0 if report["score"] >= min_score else 1


if __name__ == "__main__":
    sys.exit(main())
