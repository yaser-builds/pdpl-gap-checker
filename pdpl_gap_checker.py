#!/usr/bin/env python3
"""
PDPL Gap Checker
================
Reviews a privacy policy / data-processing document (plain text, Arabic or
English) against a checklist derived from the Saudi Personal Data Protection
Law (PDPL) and its Implementing Regulation, and reports likely gaps with
severity and a recommended action for each.

This is an assistant tool, not legal advice and not a substitute for review
by a qualified privacy/legal professional.

Usage:
    python3 pdpl_gap_checker.py examples/sample_policy.txt
    python3 pdpl_gap_checker.py policy.txt --format md --out reports/report.md
    python3 pdpl_gap_checker.py policy.txt --format json
"""
import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict


@dataclass
class Check:
    id: str
    title_en: str
    title_ar: str
    reference: str
    severity: str
    keywords: list
    recommendation: str


CHECKS = [
    Check("controller_identity", "Controller identity & contact", "هوية المتحكم ووسيلة التواصل",
          "PDPL Art. 12 (privacy policy content)", "High",
          ["controller", "data controller", "contact us", "المتحكم", "تواصل معنا", "بيانات التواصل"],
          "Name the data controller (legal entity) and give a working contact channel for privacy requests."),
    Check("purposes", "Purposes of processing", "أغراض المعالجة",
          "PDPL Art. 10-12", "High",
          ["purpose", "purposes", "we use your data to", "to provide our services", "in order to", "for the purpose of", "purposes for which", "الغرض", "أغراض المعالجة", "نستخدم بياناتك"],
          "List each processing purpose specifically; avoid vague 'improving services' only."),
    Check("lawful_basis", "Lawful basis / consent", "الأساس النظامي / الموافقة",
          "PDPL Art. 5-6", "High",
          ["consent", "lawful basis", "legal basis", "legitimate interest", "الموافقة", "الأساس النظامي", "مصلحة مشروعة"],
          "State the lawful basis per purpose and how consent is obtained/withdrawn where relied on."),
    Check("data_categories", "Categories of personal data collected", "فئات البيانات الشخصية",
          "PDPL Art. 12", "Medium",
          ["we collect", "data we collect", "categories", "نجمع", "البيانات التي نجمعها", "فئات البيانات"],
          "List the categories of personal data collected (identity, contact, device, etc.)."),
    Check("sensitive_data", "Sensitive personal data handling", "البيانات الحساسة",
          "PDPL Art. 2, 6, 26", "High",
          ["sensitive", "health data", "biometric", "بيانات حساسة", "بيانات صحية", "بيانات حيوية"],
          "If sensitive data is processed, state the extra safeguards and explicit consent approach."),
    Check("data_subject_rights", "Data subject rights", "حقوق صاحب البيانات",
          "PDPL Art. 4, 13-18", "High",
          ["your rights", "right to access", "right to erasure", "rectification", "حقوقك", "حق الوصول", "حق الحذف", "تصحيح البيانات", "الاعتراض"],
          "Explain rights: know, access, correct, destroy, withdraw consent, complain — and how to exercise them."),
    Check("retention", "Retention period / destruction", "مدة الاحتفاظ والإتلاف",
          "PDPL Art. 18, 24", "High",
          ["retention", "retain", "retained", "retains", "how long we keep", "destruction", "الاحتفاظ", "مدة الحفظ", "إتلاف البيانات", "حذف البيانات بعد"],
          "Give retention periods or criteria per category and the destruction method."),
    Check("sharing_third_parties", "Sharing with third parties / processors", "المشاركة مع أطراف ثالثة",
          "PDPL Art. 15, 23", "High",
          ["third party", "third parties", "processors", "service providers", "we share", "طرف ثالث", "أطراف ثالثة", "مشاركة البيانات", "معالج"],
          "Name categories of recipients/processors and the purpose of each disclosure."),
    Check("cross_border", "Cross-border transfer", "نقل البيانات خارج المملكة",
          "PDPL Art. 29", "High",
          ["outside the kingdom", "cross-border", "international transfer", "خارج المملكة", "نقل البيانات إلى خارج", "تحويل البيانات"],
          "Disclose any transfer outside Saudi Arabia, destination, and transfer safeguard used."),
    Check("security_measures", "Security measures", "التدابير الأمنية",
          "PDPL Art. 19-20", "Medium",
          ["security measures", "encryption", "access control", "تدابير أمنية", "التشفير", "حماية البيانات", "ضوابط الوصول"],
          "Describe organisational/technical safeguards at a high level (encryption, access control, training)."),
    Check("breach_notification", "Breach notification", "الإشعار عن التسرب",
          "PDPL Art. 20; Implementing Regulation (breach)", "High",
          ["data breach", "breach notification", "personal data breach", "security incident involving personal data", "تسرب البيانات", "اختراق", "الإبلاغ عن حادثة", "إشعار التسرب"],
          "Commit to notifying SDAIA and affected data subjects within the regulatory timelines."),
    Check("children", "Children's data", "بيانات الأطفال",
          "PDPL Art. 6; Implementing Regulation", "Medium",
          ["children", "child", "minor", "الأطفال", "القاصرين", "دون سن"],
          "State whether children's data is processed and the guardian-consent approach."),
    Check("cookies_tracking", "Cookies & tracking", "ملفات تعريف الارتباط والتتبع",
          "PDPL Art. 12; SDAIA cookie guidance", "Medium",
          ["cookies", "tracking", "analytics", "ملفات تعريف الارتباط", "كوكيز", "التتبع"],
          "Explain cookie/tracking use and how users can control it."),
    Check("dpo", "Data Protection Officer / privacy contact", "مسؤول حماية البيانات",
          "PDPL Art. 22; DPO rules", "Medium",
          ["data protection officer", "dpo", "privacy officer", "مسؤول حماية البيانات", "ضابط حماية البيانات"],
          "Publish the DPO/privacy contact where a DPO is required or appointed."),
    Check("complaints", "Complaints to SDAIA", "الشكاوى إلى سدايا",
          "PDPL Art. 4, 33", "Medium",
          ["complaint", "sdaia", "supervisory authority", "شكوى", "سدايا", "الجهة المختصة"],
          "Tell data subjects they may complain to SDAIA if unsatisfied with the response."),
    Check("policy_updates", "Policy updates & effective date", "تحديث السياسة وتاريخ السريان",
          "PDPL Art. 12 (good practice)", "Low",
          ["last updated", "effective date", "we may update", "آخر تحديث", "تاريخ السريان", "تحديث هذه السياسة"],
          "Show last-updated/effective date and how material changes are communicated."),
]


def _matches(keyword: str, low: str) -> bool:
    """English keywords match whole words only (so 'endpoint' != 'dpo').
    Arabic keywords stay substring matches because prefixes attach to words."""
    k = keyword.lower()
    if k.isascii():
        return re.search(r"(?<!\w)" + re.escape(k) + r"(?!\w)", low) is not None
    return k in low


def analyse(text: str):
    low = re.sub(r"\s+", " ", text.lower())
    results = []
    for c in CHECKS:
        found = [k for k in c.keywords if _matches(k, low)]
        results.append({**asdict(c), "status": "mentioned" if found else "gap", "evidence": found[:3]})
    return results


def report_md(results, source_name):
    gaps = [r for r in results if r["status"] == "gap"]
    score = round(100 * (len(results) - len(gaps)) / len(results))
    lines = [
        "# PDPL Gap Check Report", "",
        f"- **Document:** {source_name}",
        f"- **Coverage score:** {score}%  ({len(results)-len(gaps)}/{len(results)} checks mentioned)",
        f"- **Gaps found:** {len(gaps)} (High: {sum(1 for g in gaps if g['severity']=='High')}, "
        f"Medium: {sum(1 for g in gaps if g['severity']=='Medium')}, "
        f"Low: {sum(1 for g in gaps if g['severity']=='Low')})", "",
        "> Assistant tool only — not legal advice. Verify every finding against the official PDPL text.", "",
        "## Gaps to fix", "",
        "| # | Gap | Reference | Severity | Recommended action |",
        "|---|-----|-----------|----------|--------------------|",
    ]
    for i, g in enumerate(sorted(gaps, key=lambda x: {"High":0,"Medium":1,"Low":2}[x["severity"]]), 1):
        lines.append(f"| {i} | {g['title_en']} ({g['title_ar']}) | {g['reference']} | {g['severity']} | {g['recommendation']} |")
    if not gaps:
        lines.append("| - | No gaps detected by keyword check | - | - | Manual legal review still recommended |")
    lines += ["", "## Mentioned (keyword evidence)", ""]
    for r in results:
        if r["status"] == "mentioned":
            lines.append(f"- **{r['title_en']}** — matched: {', '.join(r['evidence'])}")
    lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="PDPL privacy-policy gap checker")
    ap.add_argument("file", help="Plain-text policy file (Arabic or English)")
    ap.add_argument("--format", choices=["md", "json"], default="md")
    ap.add_argument("--out", help="Write report to this path instead of stdout")
    args = ap.parse_args()
    try:
        with open(args.file, encoding="utf-8-sig") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        print(f"Cannot read {args.file}: {e}", file=sys.stderr)
        return 1
    if not text.strip():
        print(f"{args.file} is empty; nothing to check.", file=sys.stderr)
        return 1
    if len(text.strip()) < 200:
        print("Warning: document is very short; results may be unreliable.", file=sys.stderr)
    results = analyse(text)
    output = (json.dumps({"source": args.file, "results": results}, ensure_ascii=False, indent=2)
              if args.format == "json" else report_md(results, args.file))
    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(output)
        except OSError as e:
            print(f"Cannot write {args.out}: {e}", file=sys.stderr)
            return 1
        print(f"Report written to {args.out}")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
