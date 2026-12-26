"""Sync gates and template acceptance for the canonical schema (spec section 3).

templates/schema.json is THE machine-readable schema and now the only copy: the
validator's embedded fallback and the sync test that policed it are retired, so the
one thing that must never drift from schema.json is templates/SCHEMA.md (the
generated human field guide). This module is that sync gate, proves a missing or
degenerate schema file fails loudly rather than resolving to a second answer, and
proves the three tier skeletons validate as the spec requires. PyYAML is a hard dependency (templates are YAML), so the module refuses to
run -- and never emits `skip:` -- when it is absent.
"""

from __future__ import annotations

try:
    import yaml
except ImportError:  # pragma: no cover - exercised only on a broken toolchain
    print('FAIL: PyYAML is required for the schema/template gates (mechanism spine must not skip)')
    raise SystemExit(1) from None

import json
import pathlib
import sys
from pathlib import Path

import render
import validate

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent / 'templates'
SCHEMA_JSON = TEMPLATES / 'schema.json'
SCHEMA_MD = TEMPLATES / 'SCHEMA.md'

CONTEXT_CODES = {'ER-ANCHOR', 'ER-XCHECK', 'ER-PREREG', 'ER-COMPREHEND'}


def _schema_json() -> dict:
    return json.loads(SCHEMA_JSON.read_text(encoding='utf-8'))


def _fail_codes(report: validate.Report) -> set[str]:
    return {f.code for f in report.failures}


def test_known_versions_carries_both():
    # The v1.1 extension is additive, so known_versions carries BOTH: a v1.0 record
    # keeps validating and a v1.1 one is recognized.
    assert _schema_json()['known_versions'] == [1, 1.1]
    assert _schema_json()['schema_version'] == 1.1


def test_v11_contrast_keys_are_present_and_readable():
    data = _schema_json()
    assert data['contrast_estimators'] == ['paired_difference']
    assert data['contrast_interval_methods'] == ['paired_t']
    for shape in ('cluster_cell', 'contrast', 'contrast_interval', 'contrast_sign_test'):
        assert shape in data['field_shapes'], shape
    assert data['field_shapes']['contrast'] == [
        'name',
        'arms',
        'estimator',
        'estimate',
        'se',
        'n_clusters',
        'interval',
        'sign_test',
    ]
    assert data['field_shapes']['contrast_sign_test'] == ['p_value', 'effective_n', 'positive']
    # Both keys are in the completeness set, so a schema.json that emptied either
    # would raise rather than silently disable the gate that reads it.
    assert 'contrast_estimators' in validate._SCHEMA_LIST_KEYS
    assert 'contrast_interval_methods' in validate._SCHEMA_LIST_KEYS


def test_schema_json_is_the_only_source():
    loaded = validate.load_schema()
    assert 'field_shapes' in loaded, 'load_schema did not read templates/schema.json'
    assert not hasattr(validate, '_EMBEDDED_SCHEMA'), 'the embedded fallback came back'


def test_a_missing_schema_file_is_loud():
    # Retiring the fallback moves this from "resolve to a second answer" to a named
    # failure. Made to fail on purpose: a gate that silently substitutes a different
    # schema is exactly the vacuous-pass shape this plugin exists to prevent.
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        missing = pathlib.Path(td) / 'nope.json'
        try:
            validate.load_schema(missing)
        except validate.SchemaError as exc:
            assert 'not found' in str(exc)
        else:
            raise AssertionError('a missing schema file resolved to something')


# --- schema.json <-> SCHEMA.md (the generated field guide) ------------------


def test_schema_markdown_does_not_claim_field_mapping():
    # T143a: the pre-registration paragraph no longer claims a field mapping
    schema = _schema_json()
    generated = render.schema_markdown(schema)
    assert 'maps the eight AsPredicted' not in generated, (
        'schema_markdown still claims a field mapping for the eight AsPredicted questions'
    )
    assert '`analysis_plan.preregistration`' in generated, (
        'schema_markdown does not mention analysis_plan.preregistration as the record location'
    )
    # Still lists all eight prereg field names from the schema
    for field in schema['prereg_fields']:
        assert f'`{field}`' in generated, f'schema_markdown does not list prereg field {field}'


def test_schema_md_is_in_sync_with_schema_json():
    generated = render.schema_markdown(_schema_json())
    on_disk = SCHEMA_MD.read_text(encoding='utf-8')  # universal newlines -> logical compare
    assert generated == on_disk, (
        'templates/SCHEMA.md is stale; regenerate with '
        '`python scripts/render.py --schema-md > templates/SCHEMA.md`'
    )


def test_the_threat_coverage_section_names_the_custom_extension():
    # T86w. validate.py accepts a `custom_<slug>` threat key beside the core enum, so the
    # generated field guide must not present the enum as the only accepted set.
    generated = render.schema_markdown(_schema_json())
    start = generated.index('### Threat coverage')
    section = generated[start : generated.index('### ', start + 4)]
    assert section.startswith('### Threat coverage (Q1, closed core set)'), (
        'the threat coverage heading still calls the whole accepted set closed'
    )
    assert 'custom_<slug>' in section, (
        'the threat coverage section does not say an extension threat is accepted as custom_<slug>'
    )
    assert 'never replaces a core key' in section


def test_the_measurement_skeleton_carries_no_result():
    # T270a. A freeze made from the skeleton must show no result-shaped value; the results
    # block is added by the user once results exist (T261a shipped the shape in SCHEMA.md).
    skeleton = yaml.safe_load((TEMPLATES / 'measurement.yaml').read_text(encoding='utf-8'))
    assert 'results' not in skeleton, 'templates/measurement.yaml still ships a results block'


def _measurement_skeleton_lines() -> list[str]:
    return (TEMPLATES / 'measurement.yaml').read_text(encoding='utf-8').splitlines()


def test_the_measurement_skeleton_calls_its_per_arm_intervals_planned():
    # T556a. The skeleton carries no `results` block, so it holds no interval: the per-arm
    # ones are planned, in analysis_plan.ci_method. The warning about what they price stays.
    lines = _measurement_skeleton_lines()
    opening = '# This skeleton models the shared-task case'
    start = next(i for i, line in enumerate(lines) if line.startswith(opening))
    paragraph = ' '.join(line.removeprefix('# ') for line in lines[start : lines.index('#', start)])
    assert 'per-arm Wilson intervals planned (`analysis_plan.ci_method`)' in paragraph, paragraph
    for warning in (
        'independent trials on a design whose unit is the prompt',
        'will be DESCRIPTIVE',
        'an upper bound on precision',
        'and the headline belongs on the clustered scale',
    ):
        assert warning in paragraph, warning


def _commented_example(key: str) -> list[str]:
    """The example in the skeleton's header that holds `<key>:`, uncommented, indent kept."""
    lines = _measurement_skeleton_lines()
    at = next(i for i, line in enumerate(lines) if line.removeprefix('#').strip().startswith(key))
    start = max(i for i in range(at) if lines[i] == '#') + 1
    return [line.removeprefix('# ') for line in lines[start : lines.index('#', at)]]


def _commented_yaml(key: str) -> dict:
    return yaml.safe_load('\n'.join(_commented_example(key)))


def test_the_measurement_skeleton_plans_its_contrast_before_the_freeze():
    # small-n-stats.md: both statistics are named up front, not after seeing the deltas. A
    # plan frozen with the Wilson method alone would not hold the contrast to be reported.
    lines = _measurement_skeleton_lines()
    text = ' '.join(line.removeprefix('#').strip() for line in lines)
    asked = text.find('before you freeze the plan, write into it the pooled contrast')
    after = text.find('What waits for the results is the numbers')
    assert 0 <= asked < after, (asked, after)

    skeleton = yaml.safe_load('\n'.join(lines))
    planned = _commented_yaml('primary_contrast:')['primary_contrast']
    (reported,) = _commented_yaml('clusters:')['contrasts']
    assert planned['outcome'] in [outcome['name'] for outcome in skeleton['outcomes']]
    assert planned['name'] == reported['name']
    assert planned['estimator'] == reported['estimator']
    assert planned['interval'] == reported['interval']['method']
    assert 'sign_test' in reported
    assert 'zero deltas dropped' in planned['sign_test']  # the tie rule is fixed up front too


def test_the_contrast_example_goes_into_the_plan_without_losing_a_key():
    # Followed to the letter: uncommented, under the `analysis_plan` the skeleton has. An
    # example that repeats that parent key replaces the plan, or is replaced by it, silently.
    lines = _measurement_skeleton_lines()
    text = ' '.join(line.removeprefix('#').strip() for line in lines)
    assert 'under the `analysis_plan` below' in text
    before = yaml.safe_load('\n'.join(lines))
    example = _commented_example('primary_contrast:')
    at = lines.index('analysis_plan:') + 1
    after = yaml.safe_load('\n'.join([*lines[:at], *example, *lines[at:]]))
    contrast = yaml.safe_load('\n'.join(example))['primary_contrast']
    plan = {**before['analysis_plan'], 'primary_contrast': contrast}
    assert after == {**before, 'analysis_plan': plan}


def test_the_measurement_skeleton_comment_lines_stay_within_100_characters():
    too_long = {
        number: len(line)
        for number, line in enumerate(_measurement_skeleton_lines(), 1)
        if line.lstrip().startswith('#') and len(line) > 100
    }
    assert too_long == {}, f'comment lines over 100 characters (line: length): {too_long}'


def test_the_schema_declares_the_result_entry_shape_er_stats_enforces():
    # T261a. check_stats requires `paired` on a between-arm comparison and `clustered_se`
    # or `unclustered_reason` when it is unpaired on a shared-task design; the canonical
    # schema declared none of them. The field guide must list a results entry's fields.
    shapes = _schema_json()['field_shapes']
    assert shapes['result_entry'] == [
        'verdict',
        'paired',
        'clustered_se',
        'unclustered_reason',
        'arms',
        'clusters',
        'contrasts',
    ]
    guide = SCHEMA_MD.read_text(encoding='utf-8')
    for field in shapes['result_entry']:
        assert f'`{field}`' in guide, field
    assert '**result_entry**' in guide


def test_the_schema_guide_states_the_verifier_hash_convention():
    # T262b. The hash ER-PREREG checks is a SHA-256 of the file's bytes at the freeze
    # commit, with the path relative to the record file; the field guide says so.
    guide = SCHEMA_MD.read_text(encoding='utf-8')
    assert 'SHA-256' in guide
    assert 'verifier.hash' in guide
    assert 'freeze commit' in guide
    assert 'relative to the record file' in guide


# --- template acceptance ----------------------------------------------------


def test_each_template_passes_schema_only_at_its_tier():
    for name in ('probe.yaml', 'measurement.yaml', 'decision.yaml'):
        path = TEMPLATES / name
        record = validate.load_record(path)
        report = validate.run_checks(record, path, schema_only=True)
        assert report.failures == [], (name, report.failures)


def test_decision_template_full_validate_fails_exactly_the_context_codes():
    path = TEMPLATES / 'decision.yaml'
    record = validate.load_record(path)
    report = validate.run_checks(record, path, schema_only=False)
    assert _fail_codes(report) == CONTEXT_CODES, _fail_codes(report)


if __name__ == '__main__':
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            try:
                fn()
            except Exception as exc:  # report any failure; never emit the ok: sentinel
                failed += 1
                print(f'FAIL {name}: {exc!r}')
    if failed:
        print(f'{failed} test(s) failed')
        sys.exit(1)
    print('ok: all schema/template tests passed')
