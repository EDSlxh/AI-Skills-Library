#!/usr/bin/env python3
"""Property-based tests for km-skill-optimization using Hypothesis."""

import sys
import warnings
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

_HERE = Path(__file__).resolve().parent
_SCRIPTS_ROOT = _HERE.parent
sys.path.insert(0, str(_SCRIPTS_ROOT))

from utils.paths import Paths  # noqa: E402


# Feature: km-skill-optimization, Property 1: Path resolution correctness
# **Validates: Requirements 1.1, 1.2, 7.1, 7.3**
@settings(max_examples=100)
@given(root_name=st.text(
    alphabet="abcdefghijklmnopqrstuvwxyz0123456789_",
    min_size=1, max_size=20
))
def test_paths_resolution_correctness(root_name):
    """For any valid root path, all Paths properties resolve to documented sub-paths.

    Property: For any valid filesystem root path, all properties of Paths(root)
    SHALL resolve to the documented sub-paths.
    """
    root = Path("/tmp/test_base") / root_name
    paths = Paths(root)
    # Paths.__init__ resolves the root, so compare against resolved path
    resolved_root = root.resolve()

    # Req 1.1: raw property resolves to <DATA_ROOT>/raw/
    assert paths.raw == resolved_root / "raw"

    # Req 1.2: artifacts_cleaned resolves to <DATA_ROOT>/artifacts/cleaned/
    assert paths.artifacts_cleaned == resolved_root / "artifacts" / "cleaned"

    # Req 7.3: views property resolves to <DATA_ROOT>/views/
    assert paths.views == resolved_root / "views"

    # Req 7.1: views sub-properties resolve correctly
    assert paths.views_projects == resolved_root / "views" / "projects"
    assert paths.views_areas == resolved_root / "views" / "areas"
    assert paths.views_resources == resolved_root / "views" / "resources"
    assert paths.views_archive == resolved_root / "views" / "archive"

    # artifacts_raw is deprecated alias for raw
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        assert paths.artifacts_raw == paths.raw


# ──────────────────────────────────────────────────────────────────────────────
# Property 2–5: Concept Indexer + Gap Detector properties
# ──────────────────────────────────────────────────────────────────────────────

import shutil
import tempfile

from index.build_concept_index import concept_candidates_from_file, slugify  # noqa: E402
from cognition.detect_gaps import detect_all  # noqa: E402
from utils.yaml_io import save_yaml, with_schema_version, today_iso  # noqa: E402


# ── Strategies ────────────────────────────────────────────────────────────────

_heading_text_strategy = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N"), min_codepoint=0x41),
    min_size=1,
    max_size=30,
).filter(lambda s: s.strip() != "")

_concept_name_strategy = st.text(
    alphabet=st.characters(
        whitelist_categories=("L", "N"),
        min_codepoint=0x41,
    ),
    min_size=1,
    max_size=30,
).filter(lambda s: s.strip() != "")


# Feature: km-skill-optimization, Property 2: depth=2 时 H2 扫描包含性
# **Validates: Requirement 5.1**
@settings(max_examples=100)
@given(h2_titles=st.lists(_heading_text_strategy, min_size=1, max_size=5))
def test_depth2_includes_h2_headings(h2_titles):
    """With depth=2, H2 headings SHALL appear as concept candidates.

    Property: WHEN the --depth 2 flag is passed, THE Concept_Indexer SHALL scan
    both H1 and H2 headings as concept candidates.
    """
    tmp_dir = Path(tempfile.mkdtemp())
    try:
        # Build a markdown file containing only H2 headings
        lines = ["---\ntitle: test\n---\n"]
        for title in h2_titles:
            lines.append(f"## {title}\n\n")

        md_path = tmp_dir / "test_doc.md"
        md_path.write_text("".join(lines), encoding="utf-8")

        candidates = concept_candidates_from_file(md_path, tmp_dir, depth=2)

        # Every H2 title that produces a non-empty slug should be present
        for title in h2_titles:
            slug = slugify(title)
            if slug:
                assert slug in candidates, (
                    f"H2 slug '{slug}' (from '{title}') missing from candidates={candidates}"
                )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# Feature: km-skill-optimization, Property 3: 默认 depth 时 H2 扫描排除性
# **Validates: Requirement 5.2**
@settings(max_examples=100)
@given(h2_titles=st.lists(_heading_text_strategy, min_size=1, max_size=5))
def test_default_depth_excludes_h2_headings(h2_titles):
    """With default depth (1), H2 headings SHALL NOT appear as concept candidates.

    Property: WHEN the --depth 2 flag is NOT passed, THE Concept_Indexer SHALL
    scan only H1 headings.
    """
    tmp_dir = Path(tempfile.mkdtemp())
    try:
        # Build a markdown file containing ONLY H2 headings (no H1)
        lines = ["---\ntitle: test\n---\n"]
        for title in h2_titles:
            lines.append(f"## {title}\n\n")

        md_path = tmp_dir / "test_doc.md"
        md_path.write_text("".join(lines), encoding="utf-8")

        candidates = concept_candidates_from_file(md_path, tmp_dir, depth=1)

        # The only candidate should be the filename slug; no H2-derived slugs
        filename_slug = slugify("test_doc")
        for title in h2_titles:
            slug = slugify(title)
            if slug and slug != filename_slug:
                assert slug not in candidates, (
                    f"H2 slug '{slug}' should NOT appear at depth=1, candidates={candidates}"
                )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# Feature: km-skill-optimization, Property 4: Frontmatter concepts slugify
# **Validates: Requirements 5.3, 5.4**
@settings(max_examples=100)
@given(concept_names=st.lists(_concept_name_strategy, min_size=1, max_size=5))
def test_frontmatter_concepts_slugified(concept_names):
    """Frontmatter concepts SHALL appear as slugified candidates.

    Property: WHEN a cleaned markdown file contains concepts: [a, b, c],
    those values SHALL appear as slugified candidates.
    """
    tmp_dir = Path(tempfile.mkdtemp())
    try:
        # Build a markdown file with frontmatter containing concepts
        concepts_yaml = ", ".join(f'"{name}"' for name in concept_names)
        content = f"---\ntitle: test\nconcepts: [{concepts_yaml}]\n---\n\nSome body text.\n"

        md_path = tmp_dir / "fm_test.md"
        md_path.write_text(content, encoding="utf-8")

        candidates = concept_candidates_from_file(md_path, tmp_dir, depth=1)

        # Every concept name that produces a non-empty slug should be in candidates
        for name in concept_names:
            slug = slugify(name)
            if slug:
                assert slug in candidates, (
                    f"Frontmatter concept slug '{slug}' (from '{name}') "
                    f"missing from candidates={candidates}"
                )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# Feature: km-skill-optimization, Property 5: 停滞检测成熟度过滤
# **Validates: Requirements 6.1, 6.2, 6.3**
@settings(max_examples=100)
@given(
    maturity=st.sampled_from(["L0", "L1", "L2", "L3", "L4"]),
    days_ago=st.integers(min_value=0, max_value=365),
)
def test_stale_detection_maturity_filter(maturity, days_ago):
    """Stale gaps SHALL only be produced for L1/L2 maturity.

    Property: For any concept YAML with a last_updated date exceeding the stale
    threshold, the gap detector SHALL produce a stale-type gap if and only if
    maturity ∈ {L1, L2}. L0, L3, L4 SHALL never produce stale gaps.
    """
    from datetime import date, timedelta

    tmp_dir = Path(tempfile.mkdtemp())
    try:
        # Create a minimal data root structure with one concept
        meta_concepts_dir = tmp_dir / "meta" / "concepts"
        meta_concepts_dir.mkdir(parents=True)

        last_updated = (date.today() - timedelta(days=days_ago)).isoformat()

        concept_data = with_schema_version({
            "concept": "test_concept",
            "aliases": [],
            "maturity": maturity,
            "reviewed": False,
            "first_seen": last_updated,
            "last_updated": last_updated,
            "sources": ["artifacts/cleaned/some_file.md"],
            "notes_ref": None,
            "promoted_history": [],
            "gaps": [],
        })

        save_yaml(meta_concepts_dir / "test_concept.yaml", concept_data)

        # Use a Paths instance pointing to tmp_dir
        paths = Paths(tmp_dir)
        stale_days = 30
        gaps = detect_all(paths, stale_days=stale_days)

        stale_gaps = [g for g in gaps if g["type"] == "stale"]

        if maturity in ("L1", "L2") and days_ago > stale_days:
            # Should produce a stale gap
            assert len(stale_gaps) == 1, (
                f"Expected 1 stale gap for maturity={maturity}, days_ago={days_ago}, "
                f"got {len(stale_gaps)}"
            )
        else:
            # Should NOT produce a stale gap
            assert len(stale_gaps) == 0, (
                f"Expected 0 stale gaps for maturity={maturity}, days_ago={days_ago}, "
                f"got {len(stale_gaps)}: {stale_gaps}"
            )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
