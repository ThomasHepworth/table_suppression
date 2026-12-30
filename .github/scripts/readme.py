"""Run the actual quick starts against the installed package in a clean process."""
import re
import subprocess
import sys
from pathlib import Path

CHECKS = {
    "python": """
assert public == [["[c]", "[c]", "25", "31"], ["[c]", "[c]", "4", "15"],
                  ["[c]", "[c]", "3", "9"], ["8", "15", "32", "55"]]
other = TableSuppression([[6,0,25],[1,10,4],[1,5,3]], add_totals="both")
assert other.suppress(placeholder="[c]") == public
""",
    "r": """
stopifnot(identical(rownames(public), c("North","Central","South","Total")),
          identical(colnames(public), c("A","B","C","Total")),
          identical(as.vector(t(as.matrix(public))),
                    c("[c]","[c]","25","31","[c]","[c]","4","15",
                      "[c]","[c]","3","9","8","15","32","55")))
counts$A <- c(6,1,1)
counts$B <- c(0,10,5)
stopifnot(identical(public, suppress_table(counts, add_totals="both", placeholder="[c]")))
""",
}

if __name__ == "__main__":
    language = sys.argv[1]
    cmd = [sys.executable, "-I", "-"] if language == "python" else ["Rscript", "--vanilla", "-"]
    examples = [("README.md", CHECKS[language]), ("docs/linked.md", "")]
    if language == "python":
        examples.append(("python/README.md", CHECKS[language]))
    for path, check in examples:
        markdown = Path(path).read_text(encoding="utf-8")
        snippet, = re.findall(r"```" + language + r"\n(.*?)\n```", markdown, re.S)
        subprocess.run(cmd, input=snippet + "\n" + check, text=True, check=True)
