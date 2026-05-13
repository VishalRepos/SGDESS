"""
Structural validation test suite for the DESS ARR research paper.

Tests verify that the LaTeX paper meets the structural requirements
defined in the spec (Requirements 1–14). Run with:

    cd DESS/Research/NewPaper/
    pytest test_paper.py -v
"""

import os
import re
import pytest

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PAPER_DIR = os.path.dirname(os.path.abspath(__file__))
SECTIONS_DIR = os.path.join(PAPER_DIR, "sections")
FIGURES_DIR = os.path.join(PAPER_DIR, "figures")


def _read(filename, subdir=None):
    """Read a file relative to PAPER_DIR (or a subdir)."""
    base = SECTIONS_DIR if subdir == "sections" else PAPER_DIR
    path = os.path.join(base, filename)
    with open(path, encoding="utf-8") as f:
        return f.read()


# ===================================================================
# Req 14.1, 14.2 — File structure
# ===================================================================

class TestFileStructure:
    """Req 14.1, 14.2: Project contains required files and directories."""

    def test_main_tex_exists(self):
        assert os.path.isfile(os.path.join(PAPER_DIR, "main.tex"))

    def test_bib_file_exists(self):
        assert os.path.isfile(os.path.join(PAPER_DIR, "references.bib"))

    def test_style_file_exists(self):
        assert os.path.isfile(os.path.join(PAPER_DIR, "acl2023.sty"))

    def test_bst_file_exists(self):
        assert os.path.isfile(os.path.join(PAPER_DIR, "acl_natbib.bst"))

    def test_figures_directory_exists(self):
        assert os.path.isdir(FIGURES_DIR)

    def test_sections_directory_exists(self):
        assert os.path.isdir(SECTIONS_DIR)


# ===================================================================
# Req 14.4 — README with compilation instructions
# ===================================================================

class TestReadme:
    """Req 14.4: README.md exists with compilation commands."""

    def test_readme_exists(self):
        assert os.path.isfile(os.path.join(PAPER_DIR, "README.md"))

    def test_readme_has_pdflatex(self):
        readme = _read("README.md")
        assert "pdflatex" in readme

    def test_readme_has_bibtex(self):
        readme = _read("README.md")
        assert "bibtex" in readme


# ===================================================================
# Req 1.1, 1.4 — ACL style and anonymous submission
# ===================================================================

class TestStyleAndAnonymity:
    """Req 1.1: ACL 2023 style. Req 1.4: Anonymous submission."""

    def test_acl2023_style_loaded(self):
        main = _read("main.tex")
        assert "acl2023" in main

    def test_acl_natbib_bst(self):
        main = _read("main.tex")
        assert "acl_natbib" in main

    def test_anonymous_author(self):
        main = _read("main.tex")
        assert "Anonymous" in main


# ===================================================================
# Req 1.2 — Section order
# ===================================================================

class TestSectionOrder:
    """Req 1.2: Sections appear in the required order."""

    EXPECTED_ORDER = [
        "abstract",
        "introduction",
        "related_work",
        "methodology",
        "experimental_setup",
        "results",
        "ablation",
        "analysis",
        "conclusion",
        "limitations",
        "ethics",
    ]

    def test_section_order(self):
        main = _read("main.tex")
        # Extract \input{sections/...} in order
        inputs = re.findall(r"\\input\{sections/(\w+)\}", main)
        # Filter to only known sections (ignore appendix which comes after bibliography)
        known = [s for s in inputs if s in self.EXPECTED_ORDER]
        assert known == self.EXPECTED_ORDER

    def test_appendix_after_bibliography(self):
        main = _read("main.tex")
        bib_pos = main.find("\\bibliography{")
        appendix_pos = main.find("\\input{sections/appendix}")
        assert bib_pos < appendix_pos, "Appendix should come after bibliography"


# ===================================================================
# Req 1.5, 1.6 — Limitations and Ethics sections exist
# ===================================================================

class TestMandatorySections:
    """Req 1.5: Limitations section. Req 1.6: Ethics statement."""

    def test_limitations_section_exists(self):
        content = _read("limitations.tex", subdir="sections")
        assert "\\section{Limitations}" in content or "\\section*{Limitations}" in content

    def test_ethics_section_exists(self):
        content = _read("ethics.tex", subdir="sections")
        assert "Ethics" in content


# ===================================================================
# Req 2.1, 2.2, 2.3 — Abstract
# ===================================================================

class TestAbstract:
    """Req 2.1: ≤250 words. Req 2.2: key result. Req 2.3: negative results."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.content = _read("abstract.tex", subdir="sections")

    def _abstract_text(self):
        """Extract text between \\begin{abstract} and \\end{abstract}."""
        m = re.search(
            r"\\begin\{abstract\}(.*?)\\end\{abstract\}",
            self.content,
            re.DOTALL,
        )
        assert m, "Could not find abstract environment"
        return m.group(1)

    @staticmethod
    def _count_words(text):
        # Strip LaTeX commands, then count whitespace-separated tokens
        cleaned = re.sub(r"\\[a-zA-Z]+\{[^}]*\}", "", text)  # remove \cmd{...}
        cleaned = re.sub(r"\\[a-zA-Z]+", "", cleaned)  # remove \cmd
        cleaned = re.sub(r"[{}$~%]", " ", cleaned)
        cleaned = re.sub(r"\\.", " ", cleaned)
        return len(cleaned.split())

    def test_abstract_word_count(self):
        text = self._abstract_text()
        wc = self._count_words(text)
        assert wc <= 250, f"Abstract has {wc} words (limit 250)"

    def test_abstract_contains_key_result(self):
        assert "79.98" in self.content, "Abstract should mention 79.98% F1"

    def test_abstract_mentions_negative_results(self):
        lower = self.content.lower()
        assert "negative result" in lower, "Abstract should mention negative results"


# ===================================================================
# Req 4.1, 4.4 — Related Work subsections
# ===================================================================

class TestRelatedWork:
    """Req 4.1: ≥3 subsections. Req 4.4: negative results subsection."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.content = _read("related_work.tex", subdir="sections")

    def test_at_least_three_subsections(self):
        subsections = re.findall(r"\\subsection\{", self.content)
        assert len(subsections) >= 3, f"Found {len(subsections)} subsections, need ≥3"

    def test_negative_results_subsection(self):
        lower = self.content.lower()
        assert "negative result" in lower, "Related work should have negative results subsection"


# ===================================================================
# Req 5.2, 5.4 — Methodology subsections
# ===================================================================

class TestMethodology:
    """Req 5.2: Base architecture subsections. Req 5.4: 3 improvements."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.content = _read("methodology.tex", subdir="sections")
        self.lower = self.content.lower()

    def test_deberta_mentioned(self):
        assert "deberta" in self.lower

    def test_semgcn_mentioned(self):
        assert (
            "semgcn" in self.lower
            or "semantic gcn" in self.lower
            or "semantic graph" in self.lower
            or ("semantic" in self.lower and "gcn" in self.lower)
        )

    def test_syngcn_mentioned(self):
        assert "syngcn" in self.lower or "syntactic gcn" in self.lower or "syntactic graph" in self.lower

    def test_tin_mentioned(self):
        assert "tin" in self.content or "feature integration" in self.lower or "bilstm" in self.lower

    def test_classifier_mentioned(self):
        assert "classif" in self.lower

    def test_architecture_figure(self):
        """Req 5.3: Architecture figure via \\includegraphics."""
        assert "\\includegraphics" in self.content


# ===================================================================
# Req 6.1 — Dataset table with 4 datasets
# ===================================================================

class TestExperimentalSetup:
    """Req 6.1: Dataset table. Req 6.2: Hyperparameter table. Req 6.4: Hardware."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.content = _read("experimental_setup.tex", subdir="sections")

    def test_dataset_14lap(self):
        assert "14LAP" in self.content

    def test_dataset_14res(self):
        assert "14RES" in self.content

    def test_dataset_15res(self):
        assert "15RES" in self.content

    def test_dataset_16res(self):
        assert "16RES" in self.content

    def test_hyperparameter_v3_base(self):
        """Req 6.2: V3-Base in hyperparameter table."""
        assert "V3-Base" in self.content

    def test_hyperparameter_v3_large(self):
        """Req 6.2: V3-Large in hyperparameter table."""
        assert "V3-Large" in self.content

    def test_hyperparameter_v2_xxlarge(self):
        """Req 6.2: V2-xxLarge in hyperparameter table."""
        assert "V2-xxLarge" in self.content or "V2-xxlarge" in self.content

    def test_hardware_gpu(self):
        """Req 6.4: GPU hardware mentioned."""
        assert "A100" in self.content or "P100" in self.content

    def test_software_pytorch(self):
        """Req 6.4: PyTorch version mentioned."""
        assert "PyTorch" in self.content

    def test_software_transformers(self):
        """Req 6.4: Transformers version mentioned."""
        assert "Transformers" in self.content or "transformers" in self.content

    def test_software_pyg(self):
        """Req 6.4: PyTorch Geometric version mentioned."""
        assert "Geometric" in self.content or "PyG" in self.content


# ===================================================================
# Req 7.2, 7.3 — Results table: DESS variants and bold formatting
# ===================================================================

class TestResults:
    """Req 7.2: 3 DESS variant rows. Req 7.3: Bold best F1."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.content = _read("results.tex", subdir="sections")

    def test_dess_v3_base_row(self):
        assert "V3-Base" in self.content

    def test_dess_v3_large_row(self):
        assert "V3-Large" in self.content

    def test_dess_v2_xxlarge_row(self):
        assert "V2-xxLarge" in self.content or "V2-xxlarge" in self.content

    def test_bold_formatting(self):
        """Req 7.3: Bold formatting for best scores."""
        assert "\\textbf{" in self.content


# ===================================================================
# Req 8.1, 8.2 — Ablation table with configurations and deltas
# ===================================================================

class TestAblation:
    """Req 8.1: Ablation configurations. Req 8.2: Specific deltas."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.content = _read("ablation.tex", subdir="sections")
        self.lower = self.content.lower()

    def test_d2e2s_baseline(self):
        assert "D2E2S" in self.content

    def test_enhanced_semgcn(self):
        assert "SemGCN" in self.content

    def test_contrastive_learning(self):
        assert "contrastive" in self.lower

    def test_boundary_refinement(self):
        assert "boundary" in self.lower

    def test_cross_attention(self):
        assert "cross-att" in self.lower or "cross att" in self.lower

    def test_delta_contrastive(self):
        """Req 8.2: -1.04% delta for contrastive learning."""
        assert "1.04" in self.content

    def test_delta_boundary(self):
        """Req 8.2: -5.68% delta for boundary refinement."""
        assert "5.68" in self.content


# ===================================================================
# Req 10.1–10.4 — Limitations content
# ===================================================================

class TestLimitations:
    """Req 10.1–10.4: Limitations section content."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.content = _read("limitations.tex", subdir="sections")
        self.lower = self.content.lower()

    def test_computational_cost(self):
        """Req 10.1: Computational cost acknowledged."""
        assert "computational cost" in self.lower or "compute" in self.lower

    def test_span_length(self):
        """Req 10.2: Span length constraint acknowledged."""
        assert "span" in self.lower and ("8" in self.content or "length" in self.lower)

    def test_english_only(self):
        """Req 10.3: English-only evaluation acknowledged."""
        assert "english" in self.lower

    def test_architecture_specific(self):
        """Req 10.4: Architecture-specific negative results acknowledged."""
        assert "architecture" in self.lower or "specific" in self.lower


# ===================================================================
# Req 11.1, 11.2 — Ethics content
# ===================================================================

class TestEthics:
    """Req 11.1: Public datasets. Req 11.2: Environmental impact."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.content = _read("ethics.tex", subdir="sections")
        self.lower = self.content.lower()

    def test_publicly_available(self):
        """Req 11.1: Publicly available datasets mentioned."""
        assert "publicly available" in self.lower or "public" in self.lower

    def test_environmental_impact(self):
        """Req 11.2: Environmental impact acknowledged."""
        assert "environmental" in self.lower or "compute cost" in self.lower or "gpu-hours" in self.lower


# ===================================================================
# Req 13.1–13.4 — Appendix structure
# ===================================================================

class TestAppendix:
    """Req 13.1–13.4: Appendix contains required supplementary material."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.content = _read("appendix.tex", subdir="sections")
        self.lower = self.content.lower()

    def test_hyperparameter_table(self):
        """Req 13.1: Full hyperparameter tables."""
        assert "hyperparameter" in self.lower or "\\begin{table" in self.content

    def test_dataset_statistics(self):
        """Req 13.2: Dataset statistics with sentiment distribution."""
        assert "sentiment" in self.lower or "POS" in self.content

    def test_example_outputs(self):
        """Req 13.3: Example model outputs."""
        assert "example" in self.lower or "prediction" in self.lower or "predicted" in self.lower

    def test_training_curves_figure(self):
        """Req 13.4: Training curves figure."""
        assert "training_curves" in self.content or "training curve" in self.lower


# ===================================================================
# Req 12.3 — Core references in .bib
# ===================================================================

class TestReferences:
    """Req 12.3: Core references exist in references.bib."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.bib = _read("references.bib")

    def test_d2e2s_entry(self):
        assert "zhao2024dual" in self.bib

    def test_deberta_entry(self):
        assert "he2021deberta" in self.bib

    def test_debertav3_entry(self):
        assert "he2023debertav3" in self.bib
