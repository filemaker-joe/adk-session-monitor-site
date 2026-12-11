#!/usr/bin/env python3
"""Builds the new Comment for every field: human-readable name, usage, synonyms, key status.
Format (one line): Name: <readable name>. Usage: <layouts and scripts>. Synonyms: <list>. Key: <status>.
Inputs: audit/ddl_inputs/ (analysis.json, fields_detail.ndjson, relations.ndjson) and the scripts read in
the scratchpad (scripts.json). Output: Flexlink_Quill_field_comments_DRAFT.tsv, a dry-run ops file and a review page.
Draft only; nothing here writes to a FileMaker file. Run: python3 -I build_field_comments.py"""
import json, re, os, collections
HERE = os.path.dirname(os.path.abspath(__file__)); IN = os.path.join(HERE, "ddl_inputs")
SCRIPTS = "/private/tmp/claude-501/s/282550028581/scratchpad/audit/scripts.json"
P = "DEPRECATED_2026_12_10_"
REN = {("Interface","gMessageTemplateID"),("Interface","Plant City"),("MessageAttachments","ContainerBase64"),
       ("User_prefs","SignatureHTML"),("QuillPixelLog","LogTime"),("QuillPixelLog","ForwardedFor"),("QuillPixelLog","Quarey")}

# readable names: only where splitting the field name would not read well (also fixes spelling in names)
HUMAN = {"MessageUUID":"Message ID","MessageRecepiantUUID":"Message Recipient ID","AttachmentUUID":"Attachment ID","VideoUUID":"Video ID",
 "MessageTemplateTagUUID":"Template Tag ID","MessageViewID":"Message View ID","creationTStamp":"Created Timestamp","modTStamp":"Modified Timestamp",
 "creationAccount":"Created By","modAccount":"Modified By","creationScript":"Created By Script","modScript":"Modified By Script",
 "creationLayout":"Created On Layout","modLayout":"Modified On Layout","modFields":"Modified Fields","Sent Timestamp":"Sent Timestamp",
 "from":"From Address","SelfBoolean":"Send Copy To Self","SignatureBoolean":"Include Signature","TemplateBoolean":"Is Template",
 "AnomymousBoolean":"Send Anonymously","AynomousBoolean":"Send Anonymously By Default","ActiveBollean":"Is Active","Active_Boolean":"Is Active",
 "ValidBoolean":"Is Valid","SilentBoolean":"Send Silently","DevBoolean":"Is Developer","AdminBoolean":"Is Administrator",
 "OrderNo":"Order Number","CustNum":"Customer Number","KalaID":"Kala ID","PlantID":"Plant ID","JSON":"JSON Data","MessageTypeID":"Message Type ID",
 "Message_TypeID":"Message Type ID","emailBodyFile":"E-mail Body File","PDF_Container":"PDF File","recipientsTO":"To Recipients",
 "recipientsCC":"CC Recipients","recipientsBCC":"BCC Recipients","DEV_LayoutName":"Developer Trace: Layout Name","DEV_LayoutID":"Developer Trace: Layout ID",
 "DEV_Filename":"Developer Trace: File Name","DEV_Scriptname":"Developer Trace: Script Name","DEV_ScriptID":"Developer Trace: Script ID",
 "DEV_Hostname":"Developer Trace: Host Name","SMTP_URL":"SMTP Server URL","SMTP_Port":"SMTP Server Port","xxx gMessageUUID":"Selected Message ID (global)",
 "gText20":"General Text Entry (global)","gAccountName":"Signed-in Account Name (global)","SampleJSON":"Sample JSON","PublicBaseURL":"Public Base URL",
 "SampleJSONblock":"Sample JSON Block","SampleJSONfull":"Sample JSON Full","ScriptIDmk_used":"Script ID Used","PrintScriptname":"Print Script Name",
 "IconBase64":"Icon (Base64 Text)","Size_KB":"Size In KB","DateCreation":"Date Added","UserID":"Added By Account","Containter":"Video File",
 "FowardedFor":"Forwarded For","ViewedTStamp":"Viewed Timestamp","IPAddress":"IP Address","UserAgent":"User Agent","ISP":"Internet Provider",
 "LogLineKey":"Log Line Key","DateActivated":"Date Activated","DateModified":"Last Login Date","ExtendedPrivs":"Extended Privileges",
 "MessageCOUNTsql":"Message Count (SQL)","AppName":"App Name","gMessageTemplateID":"Selected Message Template ID (global)","Plant City":"Plant City","COMMENT":"Comment","SOLUTION_ID":"Solution ID","INSP_ADDRESS":"INSP Address",
 "INSP_FILE_NAME":"INSP File Name","PARAMS":"Parameters","LAST_ERROR":"Last Error","LAST_ERROR_MESSAGE":"Last Error Message",
 "GENERATE_LOCALLY":"Generate Locally","INSP_PASSWORD":"INSP Password","Script Parameter":"Script Parameter","ActivityLog":"Activity Log",
 "body":"Body","Uses":"Uses Count","Views":"Views Count","Constant":"Constant (relationship key)","Container":"File"}
# synonyms: suggestions a person should confirm
SYN = {"MessageUUID":"message key, message identifier","subject":"title, heading, topic","body":"content, message text, text","from":"sender, sender address, reply-to",
 "Sent Timestamp":"sent date, date sent, send time","Status":"state, stage","TemplateName":"template title","Views":"opens, open count, read count",
 "creationTStamp":"created date, date created, created on","modTStamp":"modified date, last changed, updated on","creationAccount":"created by, author, owner",
 "modAccount":"modified by, last editor","UserAccount":"owner, sender account, user","MessageTypeID":"channel, type, message channel","Title":"name, label",
 "Description":"details, summary, notes","Address":"e-mail address, number, handle, recipient","Name":"display name, recipient name","Type":"kind, role, file type",
 "Filename":"file name, attachment name","Size_KB":"file size, size","Container":"file, attachment, document","IPAddress":"IP, visitor address",
 "Platform":"operating system, OS","Browser":"web browser","DeviceType":"device, device class","Referrer":"referer, source page","City":"town","Country":"nation",
 "Latitude":"lat","Longitude":"long, lng","ViewedTStamp":"opened at, view time","Tag":"placeholder, merge field, variable","Purpose":"meaning, what it is for",
 "Example":"sample value, sample","SMTP_URL":"mail server, e-mail server","SMTP_Port":"mail port","AccountName":"user name, login","AdminBoolean":"admin, administrator flag",
 "DevBoolean":"developer flag, dev mode","SilentBoolean":"quiet send","SelfBoolean":"copy me, bcc me","SignatureBoolean":"signature on","AnomymousBoolean":"no-reply send, hide sender",
 "Active_Boolean":"enabled, active flag","ActiveBollean":"enabled, active flag","TemplateBoolean":"template flag, is template","ActivityLog":"history, event log, audit trail",
 "PurchaseOrderID":"PO number, PO","OrderNo":"order number, order id","CustNum":"customer number, customer id","ContactID":"contact number","ItemID":"item number, sku",
 "JSON":"merge data, template values","SampleJSON":"example data","PublicBaseURL":"tracking URL, pixel host","Icon":"picture, symbol","SortOrder":"order, position, sequence",
 "Notes":"comments, remarks","MessageTemplateID":"template key, template id","Message_TypeID":"type key, channel id","AppName":"web viewer app, app to show"}
SYN.update({
 "creationScript":"created by script, origin script","creationLayout":"created on layout, origin layout","modScript":"last script, modified by script",
 "modLayout":"last layout, modified on layout","modFields":"changed fields, edited fields","emailBodyFile":"body file, e-mail file",
 "Constant":"constant, key of 1, relationship anchor","PlantID":"plant number, plant","KalaID":"kala number, kala",
 "DEV_LayoutName":"debug layout name, trace layout","DEV_LayoutID":"debug layout id, trace layout id","DEV_Filename":"debug file name, trace file",
 "DEV_Scriptname":"debug script name, trace script","DEV_ScriptID":"debug script id, trace script id","DEV_Hostname":"debug host, trace host",
 "recipientsTO":"to list, to addresses, recipients","recipientsCC":"cc list, cc addresses","recipientsBCC":"bcc list, bcc addresses",
 "PDF_Container":"pdf, pdf file, printout","TemplateID":"template key, source template","xxx gMessageUUID":"selected message, current message id",
 "gText20":"scratch text, general entry, login entry","gAccountName":"signed-in user, current account","Uses":"use count, times used",
 "Script Parameter":"send parameter, script option","PrintScriptname":"print script, print routine","IconBase64":"icon text, base64 icon",
 "AttachmentUUID":"attachment key, file id","DateCreation":"date added, upload date","UserID":"added by, uploaded by",
 "MessageRecepiantUUID":"recipient key, recipient id","ValidBoolean":"valid address, passed validation","ValidErrorResponse":"validation error, check error",
 "ValidConfidence":"validation score, confidence","COMMENT":"note, remark","SOLUTION_ID":"solution number, INSP solution","INSP_ADDRESS":"INSP host, INSP server",
 "INSP_FILE_NAME":"INSP file, file name","PARAMS":"parameters, arguments","LAST_ERROR":"error code, last error number","LAST_ERROR_MESSAGE":"error text, last failure",
 "GENERATE_LOCALLY":"local generation, use local","INSP_PASSWORD":"INSP secret, login password","ScriptIDmk_used":"script id, linked script",
 "SampleJSONblock":"sample block, example block","SampleJSONfull":"sample data, full example","VideoUUID":"video key, video id","Containter":"video, movie file, clip",
 "AccountGroup":"privilege group, role","AynomousBoolean":"anonymous default, hide sender default","DateActivated":"signup date, first login",
 "DateModified":"last login, last seen","ExtendedPrivs":"extended privilege, permissions","MessageCOUNTsql":"message total, message count",
 "MessageTemplateTagUUID":"tag key, tag id","MessageViewID":"view key, open id","FowardedFor":"x-forwarded-for, proxy address","UserAgent":"browser string, ua",
 "Language":"locale, accept language","Region":"state, province","ISP":"internet provider, carrier","LogLineKey":"log line id, import key","Path":"request path, url path"})
SYN_OVR = {("Messages","Status"):"state, send status",("MessageTemplates","Status"):"state, template status",("Messages","Container"):"saved message file, eml",
           ("MessageViews","MessageUUID"):"opened message, message id",("MessageAttachments","Type"):"mime type, file type",("MessageRecipients","Type"):"to/cc/bcc, recipient role"}

def jl(path):
    for l in open(path):
        l = l.strip()
        if l: yield json.loads(l)
ana = json.load(open(os.path.join(IN, "analysis.json")))["fields"]
det = {}
for j in jl(os.path.join(IN, "fields_detail.ndjson")):
    if j.get("status") == "ok":
        for f in j["result"]["items"]: det[(f["table"]["name"], f["name"])] = f
def cur(t, n): return P + n.replace("Plant City", "Plant_City") if (t, n) in REN else n
def is_pk(f):
    o = f["options"]; ae = o["autoEnter"]; txt = (ae.get("calculation") or {}).get("text", "")
    return bool(o.get("primaryKey")) or ae["type"] == "serial" or (ae["type"] == "calc" and re.search(r"Get\s*\(\s*UUID", txt) is not None)
pk = {k for k, f in det.items() if is_pk(f)}
fk = collections.defaultdict(set)
for j in jl(os.path.join(IN, "relations.ndjson")):
    for r in j["result"]["items"]:
        lt, rt = r["left"]["table"]["name"], r["right"]["table"]["name"]
        if lt == rt: continue
        for p in r["predicates"]:
            if p["op"] != "=": continue
            lf, rf = p["leftField"], p["rightField"]
            if (rt, rf) in pk and (lt, lf) not in pk: fk[(lt, lf)].add(rt)
            if (lt, lf) in pk and (rt, rf) not in pk: fk[(rt, rf)].add(lt)
# scripts that mention each field (script names), via the table occurrences of its base table
scripts = json.load(open(SCRIPTS))
to_of = collections.defaultdict(set)
for j in jl(os.path.join(IN, "relations.ndjson")):
    for r in j["result"]["items"]:
        for side in ("left", "right"): to_of[r[side]["table"]["name"]].add(r[side]["name"])
def script_names(t, n):
    pats = [re.escape(to) + r"::" + re.escape(n) + r"(?![\w])" for to in to_of[t] | {t}]
    rx = re.compile("|".join(pats))
    return sorted(s["name"] for s in scripts if rx.search(json.dumps(s["body"])))
def split_name(n):
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", n.replace("_", " "))
    return " ".join(w if w.isupper() else w[:1].upper() + w[1:] for w in s.split())
def few(xs, k=3): return ", ".join(xs[:k]) + (f" and {len(xs)-k} more" if len(xs) > k else "")

rows, review = [], []
for r in ana:
    t, n = r["table"], r["field"]
    c = cur(t, n)
    hn = HUMAN.get(n) or split_name(n)
    lay = [x.strip() for x in r["layoutNames"].split(";") if x.strip()]
    scr = script_names(t, n)
    if n.startswith(P) or (t, n) in REN:
        usage = "Not used by any layout or script."
        syn = "none"
        keyst = "Not a key"
        text = f"Name: {hn}. Deprecated, do not use. Usage: {usage} Synonyms: {syn}. Key: {keyst}."
    else:
        usage = ("Layouts: " + few(lay) + ". " if lay else "") + ("Scripts: " + few(scr) + "." if scr else "")
        if not lay and not scr: usage = "Not referenced on any layout or script."
        syn = SYN_OVR.get((t, n)) or SYN.get(n)
        if not syn: syn = "none listed"; review.append((t, c, "no synonyms written"))
        if (t, n) in pk: keyst = "Primary key"
        elif fk.get((t, n)): keyst = "Foreign key to " + ", ".join(sorted(fk[(t, n)])) + (" (global)" if det[(t, n)]["options"]["global"] else "")
        elif det.get((t, n), {}).get("options", {}).get("global"): keyst = "Not a key (global)"
        else: keyst = "Not a key"
        text = f"Name: {hn}. Usage: {usage.strip()} Synonyms: {syn}. Key: {keyst}."
    rows.append((t, c, text))
open(os.path.join(HERE, "Flexlink_Quill_field_comments_DRAFT.tsv"), "w").write("\n".join("\t".join(x) for x in rows) + "\n")
with open(os.path.join(HERE, "Flexlink_Quill_field_comments_DRAFT.ndjson"), "w") as o:
    for t, c, text in rows: o.write(json.dumps({"op": "update:field", "table": t, "name": c, "comment": text}) + "\n")
rep = ["# Field comments (new format): review report (DRAFT)", "", f"{len(rows)} comments. Format: Name, Usage, Synonyms, Key.", "",
       "Synonyms are suggestions from the field name and role; confirm them. Usage lists layouts and scripts that reference the field by name.", "",
       "## Needs a person", ""] + [f"- {t}::{c}: {why}" for t, c, why in review]
open(os.path.join(HERE, "Flexlink_Quill_field_comments_review_DRAFT.md"), "w").write("\n".join(rep) + "\n")
print(len(rows), "comments;", len(review), "need synonyms")
