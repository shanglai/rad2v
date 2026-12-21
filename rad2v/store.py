"""Writes facts as one SQLite file and one canonical JSON file, and hashes their contents."""

import hashlib
import json
import os
import sqlite3

# Each table's columns. Every row has all of them, and a list or dict is stored as JSON text.
TABLES = {
    "meta": "key value",
    "crates": "id origin uses_core name package kind root rule_kinds rule_names deps test_deps dep_crates proved "
    "unproved unproved_tests axioms o3 optimize_too foreign_deps has_foreign marks settings dialect "
    "unconfined limited_modules default_tactics",
    "rules": "package file line kind name attributes",
    "files": "origin crate path module dialect reachable bytes sha256 link_target",
    "items": "id origin crate file module name path kind line start end header_end visibility modifiers "
    "attributes dialect container_kind container trait subject owner in_macro generics parameters "
    "result where_text has_body foreign abi marks panics ends io mark_source is_test should_panic "
    "ignored cfg_test reachable loops proves closures",
    "clauses": "id origin item position kind name text line start end",
    "spec_references": "owner owner_kind crate name via status definition_file definition_name "
    "definition_line file line",
    "spec_definitions": "crate file name kind public modifiers folder line signature holes "
    "link_target use",
    "calls": "caller position kind name line start on_self receiver receiver_type arity resolution target "
    "candidates options approximate",
    "proof_answers": "origin crate name file line holes style fields kind target item match",
    "proof_files": "crate path module given holes declarations",
    "default_tactics": "crate name file line",
    "ghosts": "id crate file module form owner name part text line start end",
    "diagnostics": "crate file line message",
    "functions": "item origin crate module has_contract contract_source contract_item functional "
    "spec_names answers answer_holes answer_styles covered_by tests claim behavior deductions panics "
    "ends io",
    "modules": "crate module functions public with_contract functional with_answer tested claims "
    "behaviors",
    "crate_metrics": "crate functions public with_contract functional with_answer tested tests "
    "claims behaviors deductions review_prompts",
    "review_prompts": "rule category crate subject file line detail shown",
    "processes": "id crate entry_kind item steps external_calls ambiguous_calls is_cut",
    "process_steps": "process position depth item clauses claim behavior note",
}
TABLES = {name: columns.split() for name, columns in TABLES.items()}


def _encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def ordered(facts):
    """{table: rows}, each row with exactly its table's columns and each table in a fixed order."""
    found = {}
    for table, columns in TABLES.items():
        rows = facts[table]
        for row in rows:
            if set(row) != set(columns):
                raise ValueError(f"{table}: columns differ from the schema: {sorted(set(row) ^ set(columns))}")
        found[table] = sorted(rows, key=lambda row: [_encoded(row[name]) for name in columns])
    return found


def canonical_json(facts):
    parts = []
    for table, rows in sorted(ordered(facts).items()):
        lines = ",\n".join(_encoded(row) for row in rows)
        parts.append(f"{_encoded(table)}:[\n{lines}\n]" if rows else f"{_encoded(table)}:[]")
    return "{\n" + ",\n".join(parts) + "\n}\n"


def _cell(value):
    if isinstance(value, bool):
        return int(value)
    return _encoded(value) if isinstance(value, (list, dict)) else value


def write_sqlite(facts, path):
    if os.path.exists(path):
        os.remove(path)
    database = sqlite3.connect(path)
    try:
        for table, rows in ordered(facts).items():
            columns = TABLES[table]
            names = ", ".join(f'"{name}"' for name in columns)
            database.execute(f'CREATE TABLE "{table}" ({names})')
            marks = ", ".join("?" * len(columns))
            database.executemany(
                f'INSERT INTO "{table}" VALUES ({marks})',
                ([_cell(row[name]) for name in columns] for row in rows),
            )
        database.commit()
    finally:
        database.close()


def sqlite_hash(path):
    """A hash of every table's columns and rows. Unlike the file's, it doesn't depend on SQLite's version."""
    digest, database = hashlib.sha256(), sqlite3.connect(path)
    try:
        tables = database.execute("SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name")
        for name, sql in tables.fetchall():
            digest.update(sql.encode("utf-8") + b"\n")
            for row in database.execute(f'SELECT * FROM "{name}" ORDER BY rowid'):
                digest.update(_encoded(row).encode("utf-8") + b"\n")
    finally:
        database.close()
    return digest.hexdigest()


def write(facts, out):
    """Writes OUT.json and OUT.sqlite, and returns a line about each."""
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    text = canonical_json(facts).encode("utf-8")
    with open(f"{out}.json", "wb") as file:
        file.write(text)
    write_sqlite(facts, f"{out}.sqlite")
    return [
        f"{out}.json {len(text)} bytes, sha256 {hashlib.sha256(text).hexdigest()}",
        f"{out}.sqlite {os.path.getsize(out + '.sqlite')} bytes, content sha256 {sqlite_hash(out + '.sqlite')}",
    ]
