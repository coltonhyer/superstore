"""Offline pairwise collision checks for plugin skill descriptions."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations
import math
from pathlib import Path
import re
import unittest

from tests._skill_checks import ROOT, discover_skill_files, parse_skill_file


DEFAULT_JACCARD_CEILING = 0.65
DEFAULT_COSINE_CEILING = 0.70

STOP_WORDS = frozenset({
    "a", "about", "after", "against", "all", "also", "am", "an", "and", "any",
    "are", "as", "at", "be", "because", "been", "before", "being", "between",
    "both", "but", "by", "can", "could", "did", "do", "does", "doing", "down",
    "during", "each", "either", "else", "every", "few", "for", "from", "further",
    "had", "has", "have", "having", "he", "her", "here", "hers", "herself", "him",
    "himself", "his", "how", "i", "if", "in", "into", "is", "it", "its", "itself",
    "just", "may", "me", "might", "more", "most", "must", "my", "myself", "no",
    "nor", "not", "now", "of", "off", "on", "once", "only", "or", "other", "our",
    "ours", "ourselves", "out", "over", "own", "s", "same", "shall", "she",
    "should", "so", "some", "such", "t", "than", "that", "the", "their", "theirs",
    "them", "themselves", "then", "there", "these", "they", "this", "those",
    "through", "to", "too", "under", "unless", "until", "up", "very", "was",
    "we", "were", "what", "when", "where", "whether", "which", "while", "who",
    "whom", "whose", "why", "will", "with", "within", "without", "would", "you",
    "your", "yours", "yourself", "yourselves",
})
_TOKEN_RE = re.compile(r"[a-z0-9]+")
_POSSESSIVE_RE = re.compile(r"['\u2019]s\b")


@dataclass(frozen=True)
class PairSimilarity:
    """Pairwise Jaccard and TF-IDF cosine similarity diagnostics for two skills."""

    skill_a: str
    skill_b: str
    jaccard: float
    cosine: float
    shared_tokens: tuple[str, ...]


def load_skill_catalog(root: Path = ROOT) -> dict[str, str]:
    """Load plugin SKILL.md descriptions keyed by '<plugin>:<name>'."""
    catalog: dict[str, str] = {}
    for path in discover_skill_files(root):
        plugin = path.relative_to(root).parts[1]
        data = parse_skill_file(path)
        skill_id = f"{plugin}:{data['name']}"
        if skill_id in catalog:
            raise ValueError(f"duplicate skill identifier: {skill_id!r}")
        catalog[skill_id] = data["description"]
    return catalog


def tokenize(text: str) -> list[str]:
    """Lowercase, strip possessives, extract alphanumeric tokens, and drop stop words."""
    cleaned = _POSSESSIVE_RE.sub("", text.lower())
    return [tok for tok in _TOKEN_RE.findall(cleaned) if tok not in STOP_WORDS]


def build_tfidf_vectors(
    token_lists: Mapping[str, Sequence[str]],
) -> dict[str, dict[str, float]]:
    """Build smooth-IDF, L2-normalized TF-IDF vectors."""
    doc_count = len(token_lists)
    doc_freq: Counter[str] = Counter()
    for tokens in token_lists.values():
        doc_freq.update(set(tokens))
    idf = {
        term: math.log((doc_count + 1) / (freq + 1)) + 1.0
        for term, freq in doc_freq.items()
    }
    vectors: dict[str, dict[str, float]] = {}
    for skill_id, tokens in token_lists.items():
        counts = Counter(tokens)
        total = len(tokens) or 1
        raw = {term: (count / total) * idf[term] for term, count in counts.items()}
        norm = math.sqrt(sum(val * val for val in raw.values())) or 1.0
        vectors[skill_id] = {term: val / norm for term, val in raw.items()}
    return vectors


def analyze_pairwise_collisions(descriptions: Mapping[str, str]) -> list[PairSimilarity]:
    """Compute Jaccard and TF-IDF cosine similarities across all skill pairs."""
    tokenized = {skill_id: tokenize(desc) for skill_id, desc in descriptions.items()}
    token_sets = {skill_id: set(tokens) for skill_id, tokens in tokenized.items()}
    vectors = build_tfidf_vectors(tokenized)
    pairs: list[PairSimilarity] = []
    for skill_a, skill_b in combinations(sorted(tokenized), 2):
        vec_a, vec_b = vectors[skill_a], vectors[skill_b]
        set_a, set_b = token_sets[skill_a], token_sets[skill_b]
        shared_set = set_a & set_b
        union_len = len(set_a | set_b)
        shared = tuple(
            sorted(shared_set, key=lambda term: (-(vec_a[term] + vec_b[term]), term))
        )
        pairs.append(
            PairSimilarity(
                skill_a=skill_a,
                skill_b=skill_b,
                jaccard=len(shared_set) / union_len if union_len else 0.0,
                cosine=sum(vec_a[term] * vec_b[term] for term in shared_set),
                shared_tokens=shared,
            )
        )
    return pairs


def find_skill_collisions(
    pairs: Sequence[PairSimilarity],
    *,
    jaccard_ceiling: float = DEFAULT_JACCARD_CEILING,
    cosine_ceiling: float = DEFAULT_COSINE_CEILING,
) -> list[PairSimilarity]:
    """Return every skill pair meeting or exceeding either similarity ceiling."""
    return [
        pair
        for pair in pairs
        if pair.jaccard >= jaccard_ceiling or pair.cosine >= cosine_ceiling
    ]


def format_collision_report(
    collisions: Sequence[PairSimilarity],
    *,
    jaccard_ceiling: float = DEFAULT_JACCARD_CEILING,
    cosine_ceiling: float = DEFAULT_COSINE_CEILING,
) -> str:
    """Format diagnostic lines listing colliding skill IDs, scores, and top shared tokens."""
    lines = [
        f"Found {len(collisions)} skill collision(s) "
        f"(ceilings: Jaccard < {jaccard_ceiling:.2f}, TF-IDF cosine < {cosine_ceiling:.2f}):"
    ]
    for pair in collisions:
        top = ", ".join(pair.shared_tokens[:8]) or "<none>"
        lines.append(
            f"- {pair.skill_a} <-> {pair.skill_b}: "
            f"Jaccard={pair.jaccard:.4f}, TF-IDF cosine={pair.cosine:.4f}; shared: [{top}]"
        )
    return "\n".join(lines)


class SkillCollisionSelfTests(unittest.TestCase):
    """Self-tests for tokenization, shared frontmatter loading, and collision detection."""

    def test_tokenize_is_predictable_without_mangling(self) -> None:
        self.assertEqual(
            tokenize("Using the repository's specs, plans, and repeated reviews."),
            ["using", "repository", "specs", "plans", "repeated", "reviews"],
        )

    def test_identical_and_near_duplicate_descriptions_collide(self) -> None:
        identical = {
            "alpha:review-pr": "Review pull requests and branches for defects and report findings.",
            "beta:review-diff": "Review pull requests and branches for defects and report findings.",
            "alpha:write-docs": "Draft architecture guides and developer onboarding tutorials.",
        }
        id_collisions = find_skill_collisions(analyze_pairwise_collisions(identical))
        self.assertEqual(len(id_collisions), 1)
        self.assertAlmostEqual(id_collisions[0].jaccard, 1.0)
        self.assertAlmostEqual(id_collisions[0].cosine, 1.0)

        near_dup = {
            "core:audit-one": "Audit repository coding rules, inspect configuration, verify exceptions, and produce an evidence report.",
            "core:audit-two": "Audit repository coding rules, inspect configuration, verify exceptions, and generate an evidence summary.",
            "core:deploy-app": "Build container images and push Kubernetes manifests to staging.",
        }
        collisions = find_skill_collisions(analyze_pairwise_collisions(near_dup))
        self.assertEqual(len(collisions), 1)
        report = format_collision_report(collisions)
        self.assertIn("core:audit-one", report)
        self.assertIn("core:audit-two", report)
        self.assertNotIn("core:deploy-app", report)


class RepoSkillCollisionTests(unittest.TestCase):
    """Pairwise description collision checks across all discovered repository skills."""

    def test_pairwise_similarities_stay_below_collision_ceilings(self) -> None:
        skills = load_skill_catalog(ROOT)
        self.assertGreaterEqual(len(skills), 2, "expected at least two skills to compare")
        pairs = analyze_pairwise_collisions(skills)
        self.assertEqual(len(pairs), len(skills) * (len(skills) - 1) // 2)

        collisions = find_skill_collisions(pairs)
        self.assertEqual(collisions, [], format_collision_report(collisions))


if __name__ == "__main__":
    unittest.main()
