#!/usr/bin/env python3
"""Builds DDL annotation text for every field, following the content FileMaker's own help suggests:
purpose, foreign keys (naming the related table), primary keys, same-named fields, case, valid values;
summary fields get no annotation. Output: a TSV (table, field, text) and a review report.
Inputs (audit/ddl_inputs/): fields_detail.ndjson (filemaker read:field detail), relations.ndjson
(read:relation detail), analysis.json (existing comments), purposes.py (short purpose per field).
Run: python3 -I build_ddl_annotations.py
Draft only. Nothing here writes to a FileMaker file."""
import json, re, sys, os, collections
HERE = os.path.dirname(os.path.abspath(__file__)); IN = os.path.join(HERE, "ddl_inputs")
sys.path.insert(0, IN)
from purposes import M            # {(table, field): (purpose, inferred_flag)}

# --- facts the schema cannot show: set by a person, or observed in the DEV test data -------------
ENTITY = {"Messages": "message", "MessageAttachments": "message attachment", "MessageRecipients": "message recipient",
          "MessageTemplates": "message template", "MessageTemplateTags": "template tag", "TemplateAttachments": "template attachment",
          "MessageViews": "message view", "Message_Types": "message type", "Videos": "help video", "User_prefs": "user preference",
          "Interface": "interface", "INSP_INTEGRATION": "INSP integration", "QuillPixelLog": "pixel log entry", "ADK": "ADK"}
# valid values: list = fixed values seen in the data (observed, to confirm); "fk-title" = titles of the related type rows
VALID = {("Messages", "Status"): ["Draft", "Sent", "Failed"], ("MessageTemplates", "Status"): ["Draft"],
         ("MessageRecipients", "Type"): ["To", "CC", "BCC"],
         ("Messages", "MessageTypeID"): "fk-title", ("MessageTemplates", "MessageTypeID"): "fk-title"}
TYPE_TITLES = ["SMS", "Custom Webhook/ API", "OS Notification", "Teams", "Slack", "Text E-mail", "HTML E-mail", "Note/ Letter"]
CASE = {("Messages", "Status"): "Case matters: values are in title case.", ("MessageTemplates", "Status"): "Case matters: values are in title case.",
        ("MessageRecipients", "Type"): "Case matters: To, CC and BCC as written."}

def jl(path):
    for l in open(path):
        l = l.strip()
        if l: yield json.loads(l)

fields = []
for j in jl(os.path.join(IN, "fields_detail.ndjson")):
    if j.get("status") == "ok":
        for f in j["result"]["items"]:
            fields.append(f)
ana = {(r["table"], r["field"]): r for r in json.load(open(os.path.join(IN, "analysis.json")))["fields"]}
REN = {("Interface","gMessageTemplateID"),("Interface","Plant City"),("MessageAttachments","ContainerBase64"),
       ("User_prefs","SignatureHTML"),("QuillPixelLog","LogTime"),("QuillPixelLog","ForwardedFor"),("QuillPixelLog","Quarey")}
P = "DEPRECATED_2026_12_10_"
def old_name(t, n):  # current name -> name used in the purposes / analysis files
    if n.startswith(P):
        o = n[len(P):].replace("Plant_City", "Plant City")
        return o
    return n

# --- primary keys: FileMaker's own criteria (flag, serial, or Get(UUID) auto-enter calculation) ----
def is_pk(f):
    o = f["options"]; ae = o["autoEnter"]; txt = (ae.get("calculation") or {}).get("text", "")
    return bool(o.get("primaryKey")) or ae["type"] == "serial" or (ae["type"] == "calc" and re.search(r"Get\s*\(\s*UUID", txt) is not None)
pk = {(f["table"]["name"], f["name"]) for f in fields if is_pk(f)}

# --- foreign keys from the relationships (equal joins only; constant "x" joins and self joins are not keys)
fk = collections.defaultdict(list)       # (table, field) -> [related base table]
rels = [r for j in jl(os.path.join(IN, "relations.ndjson")) for r in j["result"]["items"]]
for r in rels:
    lt, rt = r["left"]["table"]["name"], r["right"]["table"]["name"]
    if lt == rt: continue
    for p in r["predicates"]:
        if p["op"] != "=": continue
        lf, rf = p["leftField"], p["rightField"]
        if (rt, rf) in pk and (lt, lf) not in pk: fk[(lt, lf)].append(rt)
        if (lt, lf) in pk and (rt, rf) not in pk: fk[(rt, rf)].append(lt)

names = collections.Counter(f["name"] for f in fields)
rows, review, unannotated = [], [], []
for f in sorted(fields, key=lambda f: (f["table"]["name"], f["position"])):
    t, n = f["table"]["name"], f["name"]
    if f["fieldType"] == "summary":
        unannotated.append((t, n)); continue
    on = old_name(t, n)
    key = (t, on) if (t, on) in M else (t, n)
    ent = ENTITY.get(t, t)
    parts = []
    if n.startswith(P):
        parts.append("Deprecated, do not use.")
    elif (t, n) in pk:
        parts.append(f"Primary key that uniquely identifies a {ent} record.")
    else:
        if key in M: purpose, inferred = M[key]
        else:
            purpose, inferred = (f.get("comment") or "").strip(), False
            if not purpose: purpose, inferred = f"{n} of the {ent}.", True; review.append((t, n, "no purpose written: placeholder text"))
        if inferred: review.append((t, n, "purpose inferred from the field name: confirm"))
        purpose = re.sub(r"\s*Name keeps the original spelling\.", "", purpose)
        purpose = re.sub(r"\s*(Confirmed unused|Probably unused)[^.]*\.", "", purpose).strip()
        purpose = re.sub(r"^[Ff]oreign key to \w+\.\w+\.\s*", "", purpose)
        if purpose and names[n] > 1 and not n.startswith(P) and n not in ("creationTStamp", "creationAccount", "Constant"):          # same-named field in other tables: say which table
            purpose = f"In {t}: " + purpose[0].lower() + purpose[1:] if not purpose.startswith(("1 =", "0 =")) else f"In {t}: " + purpose
        if purpose: parts.append(purpose)
        rel = sorted(set(fk.get((t, n), [])))
        if rel:
            if f["options"]["global"]:
                parts.append(f"Global holding the key of the selected record; relates to the {rel[0]} table.")
            else:
                parts.append(f"Foreign key for one-to-many relationship with {rel[0]} table.")
        v = VALID.get((t, n))
        if v == "fk-title": parts.append("Valid values are the message type IDs in Message_Types: " + ", ".join(f"MessageType{i+1} ({x})" for i, x in enumerate(TYPE_TITLES)) + ".")
        elif v: parts.append("Valid values are " + ", ".join(v[:-1]) + " and " + v[-1] + " (observed in the data, to confirm)." if len(v) > 1 else f"Valid value is {v[0]} (observed in the data, to confirm).")
        elif re.search(r"Boolean$", n) and not f["options"]["global"]: parts.append("Valid values are 1 and 0.")
        c = CASE.get((t, n))
        if c: parts.append(c)
    rows.append((t, n, " ".join(x if x.endswith((".", ")")) else x + "." for x in parts)))

open(os.path.join(HERE, "Flexlink_Quill_ddl_annotations_v2_DRAFT.tsv"), "w").write("\n".join("\t".join(r) for r in rows) + "\n")
rep = ["# DDL annotations v2: review report (DRAFT)", "", f"{len(rows)} fields annotated, {len(unannotated)} left unannotated (summary fields).", "",
       f"Primary keys found ({len(pk)}): " + ", ".join(f"{t}::{n}" for t, n in sorted(pk)), "",
       "## Foreign keys", ""] + [f"- {t}::{n} -> {', '.join(sorted(set(v)))}" for (t, n), v in sorted(fk.items())] + \
      ["", "## Needs a person", ""] + [f"- {t}::{n}: {why}" for t, n, why in review] + \
      ["", "## Data issue", "", "- Messages::Status holds a value 'Sent' followed by a carriage return in the DEV data, next to a clean 'Sent'."]
open(os.path.join(HERE, "Flexlink_Quill_ddl_annotations_v2_review_DRAFT.md"), "w").write("\n".join(rep) + "\n")
print(len(rows), "annotated;", len(pk), "primary keys;", len(fk), "foreign keys;", len(review), "to review")
