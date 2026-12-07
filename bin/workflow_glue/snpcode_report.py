"""SNPcode-branded report layout, built on the ezcharts report components.

The page keeps the ezcharts/EPI2ME Labs structure (Bootstrap styling, section
navigation, software versions and parameters tables) but replaces the header,
banner and footer with SNPcode branding.
"""
import base64
from datetime import datetime

from dominate.tags import a, button, code, div, h1, h4, img, p, section, span, style
from ezcharts.components.params import ParamsTable
from ezcharts.components.reports import Report
from ezcharts.components.theme import LAB_body_resources, LAB_head_resources
from ezcharts.components.versions import VersionsTable
from ezcharts.layout.snippets.section import Section

SNPCODE_URL = "https://www.snpcode.co.in/"

# Brand colours taken from www.snpcode.co.in and its logo.
NAVY = "#18212D"
TEAL = "#219EBC"
TEAL_DARK = "#1A7F99"
AMBER = "#FFA800"
ORANGE = "#EB5E28"

HEADER_HEIGHT = 92

BRAND_CSS = f"""
:root {{
    --snp-navy: {NAVY};
    --snp-teal: {TEAL};
    --snp-teal-dark: {TEAL_DARK};
    --snp-amber: {AMBER};
    --snp-orange: {ORANGE};
}}
body {{ color: var(--snp-navy); }}
a {{ color: var(--snp-teal-dark); }}
a:hover {{ color: var(--snp-orange); }}
.snp-nav, .snp-banner, .bg-dark {{ background-color: var(--snp-navy) !important; }}
.snp-nav {{ border-bottom: 1px solid rgba(255, 255, 255, 0.08); }}
.snp-logo img {{ height: 70px; width: auto; }}
.snp-banner h1 {{ font-weight: 700; }}
.snp-banner .snp-tagline {{ color: var(--snp-amber); }}
.snp-accent {{
    height: 5px;
    background: linear-gradient(
        90deg, var(--snp-amber) 0%, var(--snp-orange) 35%, var(--snp-teal) 100%);
}}
.btn-primary, .bg-primary {{
    background-color: var(--snp-teal) !important;
    border-color: var(--snp-teal) !important;
    color: #fff !important;
}}
.btn-primary:hover, .btn-primary:focus {{
    background-color: var(--snp-teal-dark) !important;
    border-color: var(--snp-teal-dark) !important;
}}
.badge.snp-amber {{
    background-color: var(--snp-amber) !important;
    color: var(--snp-navy);
}}
section h2, .section-title {{ color: var(--snp-navy); }}
.nav-tabs .nav-link.active, .nav-pills .nav-link.active {{
    border-top: 3px solid var(--snp-amber);
}}
.nav-link {{ color: var(--snp-teal-dark); }}
table.dataTable thead th, table thead th {{ background-color: #F2F7F9; }}
.snp-footer {{ border-top: 5px solid var(--snp-amber); }}
.snp-footer .snp-logo img {{ height: 80px; }}
.snp-note {{ font-size: 0.9em; color: #5b6670; }}
/* sample selector dropdowns in the report body */
#main-content button.dropdown-toggle {{
    border: 1px solid var(--snp-teal) !important;
    border-radius: 6px !important;
    background-color: #F2F7F9 !important;
    color: var(--snp-navy) !important;
    font-weight: 600;
    padding: 0.4rem 1rem !important;
    min-width: 12rem;
    text-align: left;
}}
#main-content .dropdown-menu {{ max-height: 22rem; overflow-y: auto; }}
#main-content .dropdown-item.active {{ background-color: var(--snp-teal); }}
"""


def logo_data_uri(logo_path):
    """Return the logo as a data URI so the report works offline."""
    with open(logo_path, "rb") as fh:
        data = base64.b64encode(fh.read()).decode("ascii")
    mime = "image/svg+xml" if logo_path.lower().endswith(".svg") else "image/png"
    return f"data:{mime};base64,{data}"


class SNPcodeReport(Report):
    """A report with SNPcode branding, versions and parameters sections."""

    def __init__(
        self,
        report_title,
        workflow_name,
        workflow_params_path,
        workflow_versions_path,
        workflow_version,
        logo_path,
        subtitle=None,
        created_date=None,
    ):
        """Create the page skeleton."""
        super().__init__(
            report_title=report_title,
            head_resources=LAB_head_resources,
            body_resources=LAB_body_resources)
        self.logo = logo_data_uri(logo_path)
        created_date = created_date or datetime.today().strftime("%Y-%m-%d")

        with self.head:
            style(BRAND_CSS)

        with self.header:
            # fixed navigation bar with the logo and a section menu
            div(style=f"margin-top: {HEADER_HEIGHT}px;")
            nav_classes = "snp-nav fixed-top d-flex align-items-center"
            inner_classes = (
                "container px-0 d-flex flex-wrap justify-content-between "
                "align-items-center py-2")
            with div(
                className=nav_classes, style=f"min-height: {HEADER_HEIGHT}px;"
            ):
                with div(className=inner_classes):
                    with a(href=SNPCODE_URL, className="snp-logo", target="_blank"):
                        img(src=self.logo, alt="SNPcode logo")
                    button(
                        "Jump to section... ",
                        cls="btn btn-primary dropdown-toggle",
                        type="button",
                        id="dropdownMenuButton",
                        data_bs_toggle="dropdown",
                        aria_haspopup="true",
                        aria_expanded="false")
                    with div(className="dropdown-menu"):
                        self._nav_main = div(__pretty=False)
                        div(cls="dropdown-divider")
                        self._nav_meta = div(__pretty=False)

            # title banner
            with div(className="snp-banner px-0"):
                with div(className="container px-0 py-4 text-white"):
                    h1(report_title)
                    p(
                        subtitle or (
                            f"Results generated by the {workflow_name} workflow "
                            "from SNPcode."),
                        className="py-1 fs-5 mb-2")
                    with div(className="d-flex flex-wrap"):
                        for text, extra in (
                            ("Research use only", "snp-amber"),
                            (created_date, "bg-secondary"),
                            (workflow_version, "bg-primary"),
                        ):
                            span(
                                text,
                                className=f"badge px-3 py-2 mb-2 me-3 {extra}",
                                style="font-size: 13px; border-radius: 6px;")
            div(className="snp-accent")

        with self.main:
            self.main_content = section(id="main-content", role="region")
            self.meta_content = section(id="meta-content", role="region")
            with self.meta_content:
                with Section("versions", "Software versions", overflow=True):
                    VersionsTable(workflow_versions_path)
                with Section("parameters", "Workflow parameters", overflow=True):
                    ParamsTable(workflow_params_path)
        self._add_nav_link(self._nav_meta, "Versions", "#versions")
        self._add_nav_link(self._nav_meta, "Parameters", "#parameters")

        with self.footer:
            with div(className="snp-footer py-5 mt-4"):
                with div(className="container px-0"):
                    with a(href=SNPCODE_URL, className="snp-logo", target="_blank"):
                        img(src=self.logo, alt="SNPcode logo", className="mb-3")
                    h4("About this report", className="pb-2")
                    p(
                        "This report was produced by the ",
                        code(workflow_name),
                        f" Nextflow workflow ({workflow_version}) from ",
                        a("SNPcode", href=SNPCODE_URL, target="_blank"),
                        ". For research use only. Not for use in diagnostic "
                        "procedures.")
                    p(
                        "This product includes software developed by Oxford "
                        "Nanopore Technologies Plc.",
                        className="snp-note")

    @staticmethod
    def _add_nav_link(group, title, href):
        with group:
            a(title, href=href, className="dropdown-item")

    def add_section(self, title, link, overflow=False):
        """Add a section to the main content, with a link in the menu."""
        href = self.get_uid("Section")
        self._add_nav_link(self._nav_main, link, f"#{href}")
        with self.main_content:
            return Section(href, title, overflow=overflow)
