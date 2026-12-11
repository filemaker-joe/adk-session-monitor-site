---
name: filemaker-ddl-annotations
description: Use when a FileMaker file needs its DDL annotations and display names (export column headers) filled in for every field. Builds the annotation and short human-readable name for each field from the schema, then writes both into Manage Database > Advanced by UI scripting, because no CLI, XML patch or plug-in function can set an annotation. Covers the TSV format, the generators, dry-run, scratch-copy trial, backup, commit and verification.
---

# FileMaker DDL annotations and display names

Sets two things per field, in Manage Database > field > Advanced:

1. **DDL annotation** ("Add annotation in Data Definition Language"). Read back with `FieldAnnotation ( file ; "TableOccurrence::field" )`. It is what an LLM sees through `GetTableDDL`.
2. **Display name**: the `fm_common` key of the "Customize field display names" calculation. Used for export column headers, so keep it short.

Proven on a production solution (166 fields, 14 tables, 2026-12-11).

## Why UI scripting

Tried and failed, do not retry:
- `filemaker` CLI `update:field` has a Comment key but no annotation key.
- FMUpgradeTool/XML patch (Replace and Modify) reports "applied" but silently drops the Annotation element.
- MBS has `FM.SelectFieldDefinition` (macOS) that only selects a field in an open Manage Database; no MBS function writes annotations.

So drive Manage Database with System Events (AppleScript). Menu clicks work; `do script` in FileMaker gives a privilege violation.

## Prerequisites (check each, never skip)

- macOS Accessibility permission for the app running `osascript`.
- **FM Loupe `cancelUnknownDialogs` must be OFF.** With it on, FM Loupe cancels Manage Database about 3.5 s after it opens, so runs fail intermittently ("window not found") and uncommitted work is discarded. It is the user's security setting: ask them to turn it off, never change it yourself. Check `~/.fmloupe/config.json` is not proof; if windows vanish, ask.
- Full Access account. The password never reaches you: the user types it in FileMaker or a terminal tab (`read -s`).
- Do not touch sibling files. Do not move, rename or delete anything. A backup is a copy only.
- Every output is a draft the user reviews. Dry-run, then ask, then apply, then verify.

## The TSV

Four tab-separated columns, no header, one row per field:

`table <tab> field <tab> annotation <tab> display name`

`table` is the base table name (the Table popup in Manage Database), not a table occurrence.

### Annotation text rules (FileMaker's own suggested content)

- Purpose: what the field holds, in plain words.
- Primary key: "Primary key that uniquely identifies a {entity} record." Use FileMaker's criteria: primary-key flag, serial number, or `Get(UUID)` auto-enter.
- Foreign key: from equal-join relationships only: "Foreign key for one-to-many relationship with {Table} table." Globals get "Global holding the key of the selected record; relates to the {Table} table."
- Same-named fields across tables get an "In {Table}: " prefix, except housekeeping fields (creationTStamp, creationAccount, Constant).
- Valid values for value-listed or fixed-set fields (Status, Type, Boolean "1 and 0"). Note case where it matters. Mark values taken from data as "observed in the data, to confirm".
- Do not annotate summary fields (the table gets only annotated fields in its DDL once any field has one).
- Deprecated fields: "Deprecated, do not use."
- **Redact credentials.** If a field's original comment contains a password or key, replace it with a pointer ("a default value exists in the original field comment; not repeated here"). This was needed for API_PASSWORD.
- Infer purposes carefully. Flag inferred ones for the user to confirm; never invent facts.

### Display name rules

- Short, plain: letters, digits and spaces only. Under about 25 characters. They are column headers.
- No "(global)", "(relationship key)", "Deprecated, do not use", "key field", colons or punctuation.
- Fix typos in the label (`Quarey` becomes `Query`), not in the field name.
- Names must not contain a double quote or backslash (the script escapes them anyway).

### Generating the TSV

`scripts/build_ddl_annotations.example.py` and `scripts/build_field_comments.example.py` are generators from that project, kept as worked examples. They read a field and relationship dump (`filemaker` CLI `read:field` with `detail`, `read:relation`) plus script bodies, and hold project dictionaries (readable names, synonyms, purposes). Copy and adapt; the dictionaries are project-specific.

## Procedure

1. **Scratch copy first.** Work on a copy of the file (not the original), open in FileMaker. Share it or find its `liveTarget` with `connectedFiles` for CLI reads.
2. Build the TSV. Review it with the user (inferred purposes, short names).
3. **Dry-run** per table on the target:
   `osascript scripts/annotate_fast.applescript dry <tsv> <Base table> <File name>`
   Every field must say "would set", none "SKIP" (SKIP means no TSV row). Counts must match the TSV. A grep for `ERROR` also matches field names like LAST_ERROR; match `^ERROR` or `  ERROR:` instead.
4. **Write one table on the scratch copy**, commit with OK in Manage Database, verify (below). Then the rest.
5. **Real file:** user opens it. Take a backup copy while it is closed (`cp -p`, check with `cmp`; backups in a temp folder can be cleared on reboot, so tell the user). Dry-run all tables. Get the user's go-ahead.
6. **Write all tables in one Manage Database session, then click OK once** (the script leaves Manage Database open for this). Stop at the first error and do not commit: Cancel discards. A run script that loops the tables, greps the log for `^ERROR`, `  ERROR:` and `execution error`, and only then clicks OK works well.
7. Verify in a fresh read (below). Report what was and was not checked.

Window argument is the file name as in the window title ("Manage Database for “<File name>”"). The script presses Cmd-Shift-D, which opens Manage Database for the frontmost file, so make sure the right file is frontmost.

## Verifying

- Annotation: write `FieldAnnotation ( "<file>" ; "<TO>::<field>" )` into a scratch field from a throwaway script in the scratch copy only, run it from the Scripts menu (click the menu item), read it with `execute_filemaker_sql`. Use table occurrence names (e.g. `Messages_ALL::Status`), not base table names. Never add test scripts to the real file.
- Quick look: `execute_filemaker_sql` returns a `ddlPreview` that shows annotations as `/*...*/`.
- Display name: reopen the field's Advanced, Specify..., and read the calculation text; Cancel out. Expect `[ "fm_common" ; "<name>" ; JSONString ]` with the other six keys empty.

## UI facts that matter

- Direct element paths are much faster than `entire contents` (about 3.5 s per field, mostly FileMaker opening its own windows):
  - Manage Database: `tab group 1`, `pop up button "Table:"`, `table 1 of scroll area 1` rows (select with `set selected of row r to true`), `text field "Field Name:"`, `button "Advanced..."`.
  - Advanced window (name starts "Advanced Options"): annotation is `text area 1 of scroll area 1`; checkbox "Customize field display names"; button "Specify...".
  - Specify Calculation window: the editor is `text area 1 of scroll area 1 of splitter group 1`. **It fills in a moment after the window appears; poll until its value is not empty**, or the script fails with "Invalid index".
- Default display-name calculation is a `JSONSetElement ( "{}" ; [ "fm_common" ; "" ; JSONString ] ; [ "fm_export" ... ] ... )` with keys fm_common, fm_export, fm_import, fm_odata, fm_sort, fm_sql, fm_table_view. The script replaces only the `fm_common` value, via perl on a temp file.
- Poll for windows with `exists (first window whose name starts with ...)`; use small delays (0.05 s).
- Windows list oddities: if Manage Database vanishes by itself, suspect FM Loupe or the user clicking. Ask before assuming.
- If the user is working in Manage Database, stop and ask; do not fight over the window.

## Gotchas

- Once any field in a table has an annotation, the table's DDL shows only annotated fields. Annotate every field you want visible.
- With no annotations at all, fields with a comment appear in the DDL with the comment text.
- Annotation compat is FileMaker 26.0.1 and later.
- Messages/MessageTemplates Status data can hold stray trailing carriage returns; note them, do not fix them in this task.
- Comments (a separate task) are written with the CLI: `update:field` with `table`, `name`, `comment`. Dry-run with `--dry-run`, apply with `--abort-on-error`, verify with a fresh-process `read:field`. Comment format used on that project: `Name: <readable name>. Usage: Layouts: ... Scripts: ... Synonyms: ... Key: Primary key | Foreign key to X | Not a key (global)`.
